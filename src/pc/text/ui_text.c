/* The port's own words in the player's language (ui_text.h). */
#include "ui_text.h"
#include "language.h"
#include <string.h>

/* An open-addressed index of the pairs, by the English words: at least twice
 * as many slots as pairs (tests/pc/ui_text_test.c), an entry the pair's number
 * and one, 0 for none. */
enum { SLOTS = 4096 };
static unsigned short slots[SLOTS];
static int indexed;
static const UiPair *pairs; /* the chosen language's; NULL for English */

static unsigned slot_of(const char *text)
{
    unsigned hash = 2166136261u;
    while (*text) hash = (hash ^ (unsigned char)*text++) * 16777619u;
    return (hash ^ hash >> 16) % SLOTS;
}

static void make_index(void)
{
    unsigned i, slot;
    for (i = 0; i < Ui_PortugueseCount && i < SLOTS / 2; i++) {
        for (slot = slot_of(Ui_Portuguese[i].english); slots[slot]; slot = (slot + 1) % SLOTS) {}
        slots[slot] = (unsigned short)(i + 1);
    }
    indexed = 1;
}

int Ui_HasLanguage(int language)
{
    return language == LANGUAGE_US || language == LANGUAGE_EN_EU || language == LANGUAGE_PT;
}

void Ui_SetLanguage(int language)
{
    if (!indexed) make_index();
    /* published last: a job's thread that asks for a word meanwhile gets the one language or the other */
    __atomic_store_n(&pairs, language == LANGUAGE_PT ? Ui_Portuguese : NULL, __ATOMIC_RELEASE);
}

const char *Ui_Text(const char *english)
{
    const UiPair *list = __atomic_load_n(&pairs, __ATOMIC_ACQUIRE);
    unsigned slot;
    if (!list || !english || !*english) return english;
    for (slot = slot_of(english); slots[slot]; slot = (slot + 1) % SLOTS) {
        const UiPair *pair = &list[slots[slot] - 1];
        if (!strcmp(pair->english, english)) return pair->local;
    }
    return english;
}
