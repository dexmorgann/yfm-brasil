#ifndef MEMORIES_PC_AI_LEVELS_H
#define MEMORIES_PC_AI_LEVELS_H
/* Game > Difficulty: how the computer's opponents play (notes/dificuldade.md).
 *
 * Tables and sums only, without the game: ai_brain.c asks them with the
 * duel's numbers, the menu and the launcher for the names, and the tests
 * walk every level against every opponent.
 *
 * Three things make an opponent harder here, and none of them is a better
 * card: what it knows how to do (`skill`), how often it fuses (`fuse`) and
 * what it is allowed to see (`window`, `sees`). Each level says where the
 * first opponent of the game starts and where the last one arrives; every
 * opponent stands somewhere between them (AiLevels_Stage), so within a level
 * the game still grows harder little by little. */

/* The number is what settings.txt keeps: a new level goes at the end. */
enum {
    AI_LEVEL_TOURNAMENT,   /* the default */
    AI_LEVEL_STROLL,
    AI_LEVEL_APPRENTICE,
    AI_LEVEL_PRIEST,
    AI_LEVEL_SHADOW,
    AI_LEVEL_NIGHTMARE,
    AI_LEVEL_ANIME,        /* 4000 life points each */
    AI_LEVEL_CHAIN,        /* fuses every turn it can */
    AI_LEVEL_EYE,          /* sees the player's face-down cards */
    AI_LEVEL_HEART,        /* picks among the next cards of its deck too */
    AI_LEVEL_LADDER,       /* follows the player's record against each one */
    AI_LEVEL_ROULETTE,     /* another level every duel */
    AI_LEVEL_ORIGINAL,     /* the disc's own scripts */
    AI_LEVEL_FAIR,         /* the player's own odds: five cards, no peeking, a fusion in any turn */
    AI_LEVEL_COUNT
};

/* What an opponent knows, by its skill. */
#define AI_SKILL_STARS 20    /* picks the better of a monster's two guardian stars */
#define AI_SKILL_SPELLS 30   /* keeps magic and equips for when they help */
#define AI_SKILL_FIELD 40    /* plans attacks and defense; below, the disc's field script does */
#define AI_SKILL_TRAPS 50    /* sets the trap that stops the strongest attacker */

/* How one opponent plays one duel. */
typedef struct {
    int level;       /* the level played: the one the roulette drew, else the setting's */
    int skill;       /* 0 to 100 (AI_SKILL_*) */
    int fuse;        /* chance in 100 that a turn with a fusion worth making makes it */
    int cap;         /* the most ATK such a fusion may have, the terrain's bonus aside; 0 for any */
    int distracted;  /* chance in 100 that a turn's monster is not the strongest */
    int window;      /* the cards it chooses among: its hand, then its deck's next ones */
    int sees;        /* whether it knows the player's face-down cards */
    int luck;        /* chance in 100 that a won card is rolled twice and the rarer kept */
    int life[2];     /* starting life points: the player's, the opponent's */
    int tricks;      /* chance in 100 that a turn in which it could fool the player does (ai_planner.h) */
} AiProfile;

#define AI_LIFE_POINTS 8000

/* English, as every text of the port's own menus is written (ui_text.h has
 * the other languages). `about` is one or two sentences for the menus. */
const char *AiLevels_Name(int level);
const char *AiLevels_About(int level);
/* The levels in the order the menus list them, easiest first and the ones
 * with a rule of their own after: the `at`th's number, -1 past the end. */
int AiLevels_Listed(int at);

/* How far into the game an opponent stands, 0 (Simon Muran) to 100
 * (Nitemare), by the disc's number for it. */
int AiLevels_Stage(int duelist);

/* The opponents the disc lets see face-down cards, by its number for them:
 * Heishin, Pegasus and the last four. */
int AiLevels_Peeks(int duelist);

/* `level` against an opponent `stage` far into the game, one of those that
 * peek or not. `wins` and `losses` are the player's against it (the ladder),
 * `seed` this duel's own number (the roulette). A level that does not exist
 * plays as the default. */
void AiLevels_Profile(AiProfile *out, int level, int stage, int peeks, int wins, int losses, unsigned seed);

/* 0 to 99, always the same for the same duel, turn and question: nothing is
 * drawn from the game's own random numbers, which a replay and the disc's
 * order of cards depend on. */
enum { AI_ROLL_FUSE, AI_ROLL_DISTRACTED, AI_ROLL_WHICH, AI_ROLL_STAR, AI_ROLL_TRICK };
int AiLevels_Roll(unsigned seed, unsigned turn, int question);

#endif
