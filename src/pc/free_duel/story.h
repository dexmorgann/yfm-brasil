#ifndef MEMORIES_PC_FREE_DUEL_STORY_H
#define MEMORIES_PC_FREE_DUEL_STORY_H
/* Scenes a mod adds to the campaign (notes/historia.md).
 *
 * The disc's story is one script and one bank of texts, and neither changes.
 * A scene of a mod's is a text of its own that the game's text box reads at a
 * point of that story: before or after the text a box opens with, in its
 * place, or where a text sets a story flag. After it the disc's own goes on where it
 * was. A mod gives them in "story/scenes.json":
 *
 *   {"scenes": [
 *       {"id": "fortune", "before": "0x051F",
 *        "unless": ["0x26", "0x70"], "once": "0x70", "won": "0x71"},
 *       {"id": "window", "at_flag": "0x6E", "instead": true}
 *   ]}
 *
 *   before     the string id, or a list of them, whose box it opens
 *   follows    the same, but told after that text, where it ends
 *   at_flag    a story flag: the scene is told where a text sets it
 *   instead    the scene stands in the disc's place: the string is not told,
 *              or the flag is not set and the text that set it ends
 *   if, unless story flags that must be set, or clear
 *   any        story flags of which one is enough
 *   beat, not_beat   duelists the save must have, or not have, a win against
 *   once       a flag that must be clear, set when the scene starts
 *   won        a flag set when the scene's duel is won
 *   after      "shop": a duel goes back to the card shop the player came
 *              from, not to the scene of the disc's it was in
 *   loss       "again": a lost duel goes back like a won one, without the
 *              "won" flag; without it a loss is a game over, as the
 *              campaign's are
 *   setting    one of the mod's settings, with "value" as in any entry
 *              (Mods_EntryUsed): the scene is told only while it is on
 *
 * One scene is told each time a box opens: the first of those told once, in
 * the order they are given, and with none of them left, those with no "once"
 * in turn, so that somebody the player will not duel yet does not stand in
 * the others' way.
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
 *   {:@name}, {jump @name}...   labels by name, each scene's its own
 *   {face mana}      a duelist's own portrait beside the box; "off" after it
 *                    takes it away, "dim" and "lit" are {fx}'s 21 and 20
 *   {duel mana 00 7200}   the duel against it: the field and the song, both
 *                    optional; it ends the scene
 *
 * Up to six portraits a scene stand where the package has the six of the
 * palace's mages and guard ({fx 4E} to {fx 53}). */

void Story_Clear(void);
/* Every applied mod's scenes, once the duelists they name are placed: read
 * and compiled in the mods' order, so that a save state finds them where they
 * were. */
void Story_Build(void);

/* What a campaign's text box opens with, for string `id`, whose text is
 * `text`: that, or a scene's in its place; and *first what to tell before it,
 * a scene or, when what is returned is one that follows it, `text`. NULL for
 * nothing. */
const unsigned char *Story_Text(int id, const unsigned char *text, const unsigned char **first);
/* A text sets a story flag: the scene to tell there, or NULL. *instead says
 * that it stands in place of the flag and of the rest of the text. */
const unsigned char *Story_AtFlag(int flag, int *instead);
/* Main_RunDuel, once the campaign's next scene is chosen: a scene's duel is
 * counted on its duelist's record, and is a game over if it was lost. */
void Story_AfterDuel(void);
/* Whether a scene has a duel with `duelist`. */
int Story_HasDuel(int duelist);

#endif
