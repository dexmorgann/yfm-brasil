/* The port's own words in Portuguese (src/pc/text/ui_text.h): every pair of the catalogue is found, its formats take
 * the arguments the English ones take, and English stays the pointer it was. Which texts of the code have no pair is
 * for tools/pc/pt/check_ui.py, which reads the code. */
#include "pc/text/language.h"
#include "pc/text/ui_text.h"
#include <stdio.h>
#include <string.h>

static int failures;
#define CHECK(condition, ...) \
    do { \
        if (!(condition)) { \
            printf("FAIL %s:%d: ", __FILE__, __LINE__); \
            printf(__VA_ARGS__); \
            putchar('\n'); \
            failures++; \
        } \
    } while (0)

/* The next directive of `text` that takes an argument, or NULL: its length in `length`, its precision being .0 in
 * `silent` (what the English says and the translation does without: "%.0s"). */
static const char *directive(const char *text, int *length, int *silent)
{
    for (; (text = strchr(text, '%')) != NULL; text += 2) {
        const char *at = text + 1;
        if (*at == '%') continue;
        at += strspn(at, "-+ #0");
        at += strspn(at, "*0123456789");
        *silent = 0;
        if (*at == '.') {
            *silent = at[1] == '0' && at[2] == 's';
            at++;
            at += strspn(at, "*0123456789");
        }
        at += strspn(at, "hlzjtL");
        *length = (int)(at - text) + (*at != 0);
        return text;
    }
    return NULL;
}

/* Everything of a directive but its flags: "%-3d" and "%3d" take the same argument. */
static int same_argument(const char *a, int a_length, const char *b, int b_length)
{
    size_t a_flags = strspn(a + 1, "-+ #0"), b_flags = strspn(b + 1, "-+ #0");
    a_length -= (int)a_flags;
    b_length -= (int)b_flags;
    return a_length == b_length && !strncmp(a + 1 + a_flags, b + 1 + b_flags, (size_t)a_length - 1);
}

static void check_directives(const UiPair *pair)
{
    const char *en = pair->english, *local = pair->local;
    if (strstr(en, "%Y")) return; /* a date's: strftime's directives take no argument, and their order is the language's */
    for (;;) {
        int en_length = 0, local_length = 0, silent = 0, ignored;
        en = directive(en, &en_length, &ignored);
        local = directive(local, &local_length, &silent);
        if (!en || !local) {
            CHECK(!en && !local, "one has more directives: \"%s\" / \"%s\"", pair->english, pair->local);
            return;
        }
        CHECK((silent && en[en_length - 1] == 's') || same_argument(en, en_length, local, local_length),
              "%.*s became %.*s: \"%s\" / \"%s\"", en_length, en, local_length, local, pair->english, pair->local);
        en += en_length;
        local += local_length;
    }
}

/* UTF-8, and nothing past Latin-1: the faces the menus use have no more for sure. */
static int drawable(const char *text)
{
    const unsigned char *at = (const unsigned char *)text;
    for (; *at; at++) {
        if (*at == '\n' || (*at >= 0x20 && *at < 0x7F)) continue;
        if ((*at != 0xC2 && *at != 0xC3) || at[1] < 0x80 || at[1] > 0xBF) return 0;
        at++;
    }
    return 1;
}

static size_t spaces_at_end(const char *text)
{
    size_t length = strlen(text), end = length;
    while (end && (text[end - 1] == ' ' || text[end - 1] == '\n')) end--;
    return length - end;
}

int main(void)
{
    static const char unknown[] = "words no unit of the port has";
    unsigned i;
    CHECK(Ui_Text(Ui_Portuguese[0].english) == Ui_Portuguese[0].english, "not English before the language is known");
    CHECK(Ui_HasLanguage(LANGUAGE_PT) && Ui_HasLanguage(LANGUAGE_US) && Ui_HasLanguage(LANGUAGE_EN_EU) &&
          !Ui_HasLanguage(LANGUAGE_FR), "Ui_HasLanguage");
    Ui_SetLanguage(LANGUAGE_PT);
    CHECK(Ui_Text(NULL) == NULL && !*Ui_Text(""), "no text");
    CHECK(Ui_Text(unknown) == unknown, "a text without a pair is not itself");
    CHECK(!strcmp(Ui_Text("Save state"), "Salvar estado"), "Save state is \"%s\"", Ui_Text("Save state"));
    for (i = 0; i < Ui_PortugueseCount; i++) {
        const UiPair *pair = &Ui_Portuguese[i];
        /* The pair itself, so no two have the same English and the index has room for them all. */
        CHECK(Ui_Text(pair->english) == pair->local, "\"%s\" is \"%s\" (there twice, or past the index)", pair->english,
              Ui_Text(pair->english));
        CHECK(*pair->local, "\"%s\" has no words", pair->english);
        CHECK(drawable(pair->local), "\"%s\" has a letter past Latin-1", pair->local);
        CHECK(strspn(pair->english, " \n") == strspn(pair->local, " \n") &&
                  spaces_at_end(pair->english) == spaces_at_end(pair->local),
              "the spaces around \"%s\" are not those of \"%s\"", pair->local, pair->english);
        check_directives(pair);
    }
    Ui_SetLanguage(LANGUAGE_FR);
    CHECK(Ui_Text(Ui_Portuguese[0].english) == Ui_Portuguese[0].english, "French is only the game's text");
    Ui_SetLanguage(LANGUAGE_PT);
    CHECK(Ui_Text(Ui_Portuguese[0].english) == Ui_Portuguese[0].local, "back to Portuguese");
    Ui_SetLanguage(LANGUAGE_US);
    CHECK(Ui_Text(Ui_Portuguese[0].english) == Ui_Portuguese[0].english, "back to English");
    printf("%u pairs, %d problems\n", Ui_PortugueseCount, failures);
    return failures != 0;
}
