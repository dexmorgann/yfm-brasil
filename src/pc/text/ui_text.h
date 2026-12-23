#ifndef MEMORIES_PC_UI_TEXT_H
#define MEMORIES_PC_UI_TEXT_H
/* The port's own words -- its menus, notices, launcher, Mods and Controls
 * windows -- in the language the player chose (Game > Language). The game's
 * text is another matter: language.h and languages/.
 *
 * The code is written in English and stays readable so: Ui_Text("Save state")
 * is "Salvar estado" with Portuguese chosen, and the same pointer it was given
 * where the language has no words for it. The Portuguese is ui_pt.c, a list
 * of pairs to be read and edited by hand; tools/pc/pt/check_ui.py finds what a
 * change in the code leaves without a pair, and the pairs nothing uses.
 *
 * A text put together with snprintf translates its format, before the values
 * go in: snprintf(text, size, Ui_Text("%s takes effect..."), name). Its
 * directives must be the same, in the same order (tests/pc/ui_text_test.c).
 *
 * What a mod draws itself is never looked up; a name or a sentence of a mod's
 * that the port's windows show is, whole, and stays as it is unless it happens
 * to be one of the port's own. Any thread may ask for a word (the import's
 * and the HD pack's jobs do); only the main one sets the language. */

/* `english`, or its translation; both last as long as the program does. */
const char *Ui_Text(const char *english) __attribute__((format_arg(1)));

/* The language (LANGUAGE_*, language.h) the words are given in from now on;
 * English until the first call. */
void Ui_SetLanguage(int language);
/* Nonzero when the port's words are in `language` too, not only the game's
 * text: the English ones, which are the code's own words, and Portuguese. */
int Ui_HasLanguage(int language);

/* A language's pairs, in the order of the file (ui_pt.c). */
typedef struct { const char *english, *local; } UiPair;
extern const UiPair Ui_Portuguese[];
extern const unsigned Ui_PortugueseCount;
#endif
