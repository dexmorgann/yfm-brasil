#ifndef MEMORIES_PC_FREE_DUEL_STORY_H
#define MEMORIES_PC_FREE_DUEL_STORY_H
/* Scenes a mod adds to the campaign (notes/historia.md).
 *
 * The disc's story is one script and one bank of texts, and neither changes.
 * A scene of a mod's is a text of its own that the game's text box reads at a
 * point of that story: before or after the text a box opens with, in its
 * place, where a text sets a story flag, or where one starts a duel. After it
 * the disc's own goes on where it was. A mod gives them in "story/scenes.json":
 *
 *   {"scenes": [
 *       {"id": "fortune", "before": "0x051F",
 *        "unless": ["0x26", "0x70"], "once": "0x70", "won": "0x71"},
 *       {"id": "window", "at_flag": "0x6E", "instead": true}
 *   ]}
 *
 *   before     the string id, or a list of them, whose box it opens
 *   follows    the same, but told after that text, where it ends; not when it
 *              ends in a duel or the map
 *   at_flag    a story flag: the scene is told where a text sets it
 *   instead    the scene stands in the disc's place: the string is not told,
 *              or the flag is not set and the text that set it ends
 *   at_duel    a duelist, or a list of them: the scene is told where a text of
 *              the disc's starts the campaign's duel with it, which starts when
 *              the scene ends, unless it opens the map. It has a "once": that
 *              is how the text, back at the duel, knows it was told
 *   if, unless story flags that must be set, or clear
 *   any        story flags of which one is enough
 *   beat, not_beat   duelists the save must have, or not have, a win against
 *              (each of the conditions is looked at where the scene would be told)
 *   once       a flag that must be clear, set when the scene starts
 *   won        a flag set when the scene's duel is won
 *   after      "shop": a duel goes back to the card shop the player came
 *              from, not to the scene of the disc's it was in; to that one
 *              still in a story that has been to no shop yet
 *   loss       "again": a lost duel goes back like a won one, without the
 *              "won" flag; without it a loss is a game over, as the
 *              campaign's are
 *   setting    one of the mod's settings, with "value" as in any entry
 *              (Mods_EntryUsed): the scene is told only while it is on
 *
 * One scene is told each time a box opens, and one where its text ends: the
 * first of those told once, in the order they are given, and with none of them
 * left, those with no "once" in turn, the one told longest ago first, so that
 * somebody the player will not duel yet does not stand in the others' way. The
 * text a scene is told over goes on as it was: the scene's own {f8 16}, a box
 * that closes with no button, is not that text's.
 *
 * A duelist one of them has a duel with is in Free Duel once it is beaten, or
 * the story is over, unless its entry has an "unlock" of its own (duelists.h).
 *
 * The flags 0x70 to 0x11F are free for "once" and "won": no text or script of
 * the disc's names them, a save keeps them, and the credits clear them with
 * the rest of the story.
 *
 * What is said is in "story/text-<language>.txt" (Language_Code; English
 * stands for a language without a file), one item a scene, "[id]" and then a
 * listing's text (notes/translation.md) with three things more:
 *
 *   {:@name}, {jump @name}...   labels by name, each scene's its own; the
 *                    disc's, by number, are in other places in other languages,
 *                    but for {call L125A}, the player's name
 *   {face mana}      a duelist's own portrait beside the box; {face mana off}
 *                    takes it away
 *   {duel mana 00 7200}   the duel against it: the field and the song, both
 *                    optional; it ends the scene, and the text under it
 *
 * A duelist in a code is one word: its id, a name of one word, or its number;
 * another mod's is its identity, "grande-torneio:solomon".
 * A label stands at the start of its line. A scene with a mistake is not told,
 * and Mods says what it is. */

/* {f8 0D}'s scene after a win, for a duel one of the port's own texts starts:
 * not one of the script's 199 but where to go back to, the scene the campaign
 * is in or the card shop the player came from. Story_DuelStarts looks up which
 * that is; written into the text as it opens, it would be missing from a save
 * state, which has the place of such a text and not what it says. The one after
 * a loss is then the number of the mod's scene the duel is in, 0 for none. */
#define STORY_BACK_HERE 0xEE
#define STORY_BACK_TO_SHOP 0xEF

struct MemoriesState;

void Story_Clear(void);
/* Every applied mod's scenes, once the duelists they name are placed: read
 * and compiled in the mods' order, so that a save state finds them where they
 * were. */
void Story_Build(void);

/* What a campaign's text box opens with, for string `id`, whose text is
 * `text`: that, or a scene's in its place; and *first the scene to tell before
 * it, or NULL. */
const unsigned char *Story_Text(int id, const unsigned char *text, const unsigned char **first);
/* That box's text is over: the scene that follows, or NULL. The box takes the
 * number of the port's own, TEXT_OWN_STORY, and none follows that. */
const unsigned char *Story_After(int id);
/* The text at `setting` sets a story flag: the scene to tell there, or NULL.
 * *instead says that it stands in place of the flag and of the rest of the
 * text. */
const unsigned char *Story_AtFlag(int flag, const unsigned char *setting, int *instead);
/* The text at `starting` starts a duel with `duelist`: the scene to tell
 * first, or NULL. */
const unsigned char *Story_BeforeDuel(int duelist, const unsigned char *starting);
/* Text_StartCampaignDuel, its operands read: the scene to go back to. */
void Story_DuelStarts(void);
/* Main_RunDuel, once the campaign's next scene is chosen: a scene's duel is
 * counted on its duelist's record, and is a game over if it was lost. */
void Story_AfterDuel(void);
/* Whether the duel just over was a scene's. */
int Story_HadDuel(void);
/* Whether a scene has a duel with `duelist`. */
int Story_HasDuel(int duelist);
/* Whose turn it is, in a save state (chunk "story-turns"). */
void Story_State(struct MemoriesState *state);

#endif
