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
    int cap;     /* the most ATK a fusion or a ritual may bring, the terrain's bonus aside; 0 for any */
    int slip;    /* 0, or how far from the strongest its monster is: 1 the next one, and round again */
    int walls;   /* holds with a wall what it can neither beat nor survive... */
    int traps;   /* ...or sets a trap that stops it */
    int clears;  /* and before either, destroys it with a magic card, which it keeps for one worth it */
    int tricks;  /* a turn to fool the player in: 1 for an ambush, 2 for a false trap too */
} AiTurn;

/* The tricks, all of them things a player does and none of them a peek.
 *
 *   ambush      a monster a little stronger than the opponent's best goes down
 *               face down, in attack, and does not attack: whoever runs into
 *               it loses the monster and is open the turn after
 *   bait        one that would lose stays in attack before a trap that stops
 *               the attacker, instead of hiding in defense
 *   false trap  a magic card that does nothing now is set as if it were one
 *
 * The hand's side of them is in AiPlanner_Hand. This is the field's: the
 * place, 0 to 4, of the monster to leave as it is this turn, or -1. Neither
 * side plays one in a turn that can win the duel. */
int AiPlanner_Lure(const HmBoard *b, const HmOptions *o, const HmRules *r);

/* The hand's play, as Hm_PlanHand gives it: result 0 when nothing in the
 * hand can be played, and the disc's script is left to find out. A card that
 * wins the duel this turn, by itself or with the attacks, goes before all else.
 *
 * A ritual is a play like a fusion, made when its monster is stronger by more
 * than its tributes are worth: its card is set face down, the way the computer
 * does one, and the field phase of the same turn sees to the rest. It waits
 * for no turn that fuses, for it needs the very cards it names; it takes no
 * more of the hand than the opponent can put together (HmOptions.materials). */
HmDecision AiPlanner_Hand(const HmBoard *, const HmOptions *, const HmRules *, const AiTurn *);

/* What the disc's field script never does for the opponents that leave their
 * field to it: turns to defense one of the eight monsters it keeps in attack
 * whatever they face (a Blue-Eyes before a 4500), when it meets a stronger one
 * and can beat none. result 0 when there is none to turn. */
HmDecision AiPlanner_Retreat(const HmBoard *b);
#endif
