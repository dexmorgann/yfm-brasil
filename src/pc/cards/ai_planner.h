#ifndef MEMORIES_PC_AI_PLANNER_H
#define MEMORIES_PC_AI_PLANNER_H
/* What the opponents of Game > Difficulty play (ai_levels.h, ai_brain.c).
 *
 * How a battle, a stance, a star or a magic card is weighed is the
 * ai-hard-mode mod's planner: the same source file, compiled here under names
 * of its own, so that the mod stays a mod and can still be turned on over
 * this. The hand is decided here instead, by a rule a player can check by
 * looking at it: the strongest of the cards it holds is played.
 *
 * Nothing here knows the game: the board is a plain copy of it. */
#define Hm_StarMatchup AiPlanner_StarMatchup
#define Hm_StarBonus AiPlanner_StarBonus
#define Hm_KeepValue AiPlanner_KeepValue
#define Hm_ChooseStar AiPlanner_ChooseStar
#define Hm_PlanHand AiPlanner_PlanHand
#define Hm_PlanField AiPlanner_PlanField
#include "../../../mods/ai-hard-mode/planner.h"

/* What this opponent does with this turn's hand, besides what HmOptions
 * says it knows. */
typedef struct {
    int cards;   /* the most cards of the hand a fusion may use: 0 or 1 for no fusion this turn */
    int cap;     /* the most ATK the fusion may have, 0 for any */
    int slip;    /* 0, or how far from the strongest its monster is: 1 the next one, and round again */
    int walls;   /* holds with a wall what it can neither beat nor survive... */
    int traps;   /* ...or sets a trap that stops it */
} AiTurn;

/* The hand's play, as Hm_PlanHand gives it: result 0 when nothing in the
 * hand can be played, and the disc's script is left to find out. */
HmDecision AiPlanner_Hand(const HmBoard *, const HmOptions *, const HmRules *, const AiTurn *);

#endif
