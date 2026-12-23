#ifndef MEMORIES_PC_FREE_DUEL_RIVALS_H
#define MEMORIES_PC_FREE_DUEL_RIVALS_H
/* More rounds for the KaibaCorp tournament (notes/torneio.md).
 *
 * The campaign's tournament is nine duels, each its own scene of the disc's:
 * the card shop, the announcer, the opponent, the duel. A duelist a mod adds
 * (duelists.h) may stand before one of them, by a "campaign" in its entry:
 *
 *   "campaign": {
 *       "before": "Rex Raptor",
 *       "title": {"en": "Challenge Match #1", "pt": "Desafio nº 1"},
 *       "intro": {"en": ["So you're the famous Yugi?"], "pt": ["..."]},
 *       "won":   {"en": ["You beat Mokuba!"], "pt": ["..."]},
 *       "character": 13,
 *       "flag": "0xD0"
 *   }
 *
 * "intro" is what it says before the duel and "won" what the card shop's
 * keeper says once it is beaten, one string a page; each may be a list for
 * every language, or an object of lists by the language's code
 * (Language_Code; English stands for one that is missing). "character" is a
 * character of the campaign's own that stands for it (1 to 64, the number
 * text code {fx} takes); without one the duelist's portrait is shown. "flag"
 * is a story flag no other text sets (0x70 to 0x11F are free): it is set when
 * the rival is beaten, and the credits clear it with the rest of the story,
 * so that the rival stands there again the next time the story is played.
 *
 * Nothing of the disc's scenes changes. While the running save has not beaten
 * the round's rival, the text the round opens with is the rival's
 * in place of the disc's, and it ends in the same {f8 0D} that starts a
 * campaign duel, so everything after it is the game's own. A win leads back
 * to the shop the player came from, and the next time out of it is either the
 * next rival or the disc's opponent; a loss is a game over, as every loss
 * of the tournament is. What was beaten is the entry's "flag" or, without
 * one, the duelist's own record in the save (Duelists_RecordSlot), so it
 * follows whichever save is loaded. The record counts beside the flag until
 * the story is first finished, for the saves made before there was a flag. */

struct JsonValue;

/* A duelist entry's "campaign": its number, or -1 (noted at `where`). */
int Rivals_Read(const char *mod, const struct JsonValue *value, const char *where);
/* The id the rival's duelist got, once every duelist is placed. */
void Rivals_Place(int rival, int duelist);
void Rivals_Clear(void);

/* Whether Free Duel shows the rival of a duelist without an "unlock": once it
 * is beaten, and in a save already past its round. */
int Rivals_Met(int rival, int wins);

/* For Duelists_Build, last: every rival's text, compiled in the order the
 * duelists were read, so that a save state finds it where it was. */
void Rivals_BuildText(void);
/* The text a campaign box opens with: string `id`, or a rival's in its
 * place. The shape Duelists_Text has, and hung off the same call. */
const unsigned char *Rivals_Text(int id, const unsigned char *text);

/* The opponent of the disc whose round `duelist` stands before, for what the
 * game decides by the opponent's number (the songs); itself for any other. */
int Rivals_StandsFor(int duelist);
/* Main_RunDuel, once the campaign's next scene is chosen: a rival's duel is
 * counted, or is the end of the tournament. */
void Rivals_AfterDuel(void);

#endif
