/* The text packs the port ships (languages, src/pc/text/language.h), each
 * through the compiler the game uses: it takes every line, and every pack has
 * the strings the English one has. A pack's letters are held to the ones the
 * game's font has and the accented ones the port draws on them (glyphs.h),
 * so none falls to a system font, which not every phone or PC has. */
#include "pc/text/glyphs.h"
#include "pc/text/listing.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static const uint32_t bases[TEXT_BANK_COUNT] = {0x801B0000u, 0x801C0000u, 0x801D0000u};
static const char *pack;
static int failures;

int TextEntries_PageLetters(int channel) { return channel == 0 ? 279 : 219; }

/* Letters outside ASCII the packs use, all drawn on retail ones or built in. */
static int encode(uint32_t character)
{
    static const uint32_t others[] = {
        0xA1, 0xAA, 0xAB, 0xB0, 0xB7, 0xBA, 0xBB, 0xBF, 0xDF, 0x152, 0x153, 0x3B1,
        0x2018, 0x2019, 0x201C, 0x201D, 0x201E, 0x2026, 0x25CB, 0x25B3, 0x25A1, 0xD7, 0x25CF, 0x2640, 0x2642};
    size_t i;
    if (character == ' ') return 0;
    if (character > ' ' && character < 0x7F) return (int)(character - ' ');
    if (character >= 0xC0 && character <= 0xFF) return 0x100 + (int)(character - 0xC0);
    for (i = 0; i < sizeof(others) / sizeof(others[0]); i++) {
        if (others[i] == character) return 0x200 + (int)i;
    }
    return -1;
}

static void report(void *context, int line, const char *message)
{
    int *count = context;
    if ((*count)++ < 10) fprintf(stderr, "%s:%d: %s\n", pack, line, message);
}

static TextUnit *load(const char *folder, const char *name, int *problems)
{
    char path[1024];
    FILE *file;
    long size;
    char *text;
    TextUnit *unit;
    snprintf(path, sizeof(path), "%s/%s.txt", folder, name);
    pack = name;
    *problems = 0;
    file = fopen(path, "rb");
    if (!file || fseek(file, 0, SEEK_END) || (size = ftell(file)) <= 0 || fseek(file, 0, SEEK_SET) ||
        !(text = malloc((size_t)size + 1)) || fread(text, 1, (size_t)size, file) != (size_t)size) {
        fprintf(stderr, "cannot read %s\n", path);
        exit(1);
    }
    fclose(file);
    text[size] = '\0';
    unit = TextListing_Compile(text, (size_t)size, bases, NULL, 0, encode, report, problems);
    free(text);
    return unit;
}

static int has(const TextUnit *unit, unsigned id)
{
    int i;
    for (i = 0; i < unit->string_count; i++) {
        if (unit->strings[i].id == id) return 1;
    }
    return 0;
}

int main(int argc, char **argv)
{
    static const char *const names[] = {"fr", "de", "it", "es", "pt"};
    const char *folder = argc > 1 ? argv[1] : "languages";
    int problems, i, k, missing;
    TextUnit *english = load(folder, "en-eu", &problems);
    if (!english || problems || !english->string_count) return 1;
    for (i = 0; i < (int)(sizeof(names) / sizeof(names[0])); i++) {
        TextUnit *unit = load(folder, names[i], &problems);
        if (!unit) return 1;
        for (k = missing = 0; k < english->string_count; k++) {
            if (!has(unit, english->strings[k].id)) {
                if (missing++ < 5) fprintf(stderr, "%s: no string %04X\n", names[i], english->strings[k].id);
            }
        }
        printf("%s: %d strings, %d problems, %d missing\n", names[i], unit->string_count, problems, missing);
        failures += problems || missing;
        TextListing_Free(unit);
    }
    TextListing_Free(english);
    return failures ? 1 : 0;
}
