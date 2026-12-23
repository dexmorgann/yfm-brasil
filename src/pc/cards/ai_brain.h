#ifndef MEMORIES_PC_AI_BRAIN_H
#define MEMORIES_PC_AI_BRAIN_H
/* Game > Difficulty in a duel (notes/dificuldade.md): the seam between the
 * game and what its opponents play here.
 *
 * ai_levels.c says how good this duel's opponent is and ai_planner.c what it
 * would play; this module reads the duel for them and hands the play back in
 * the form the disc's own scripts leave theirs (gAi_Selection), so the game
 * carries it out as it always did. At the level "Original (PS1)", and for the
 * field phase of an opponent that does not plan it yet, the disc's scripts run
 * instead, untouched. A code mod that hooks AiScript_Run (ai-hard-mode) comes
 * first, and gets here only by calling the original. */

struct MemoriesState;

/* Duel_InitSideStates, when a duel against the computer starts: the level is
 * the setting's now, and holds until the duel ends whatever is chosen in the
 * menu meanwhile. */
void AiBrain_DuelStart(void);
/* The life points a side starts with (0 the player), where no cheat, tower
 * floor or mod asked for others. */
int AiBrain_LifePoints(int side);

/* AiScript_Run, before a script's first command. 1: the play is decided, and
 * *result is what the script would have returned (1 the hand's, 2 a card of
 * the field's, 3 the end of the turn). 0: the script decides. */
int AiBrain_Run(int *result);
/* Ai_GetHandSearchCount: how many cards the opponent chooses among, its hand
 * and then the next ones of its deck. `disc` is what its row says. */
int AiBrain_Window(int disc);

/* The chance in 100 that a won card is rolled twice and the rarer one kept. */
int AiBrain_Luck(void);

/* For the picture's first seconds of a duel (level_note.h): the level when it is not
 * the one the player chose by name (the roulette's draw) or has a step to
 * tell (the ladder), else -1. *step is the ladder's, 0 to 100, or -1. */
int AiBrain_Note(int *step);

void AiBrain_State(struct MemoriesState *state);

#endif
