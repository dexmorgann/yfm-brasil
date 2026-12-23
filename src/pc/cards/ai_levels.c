/* Game > Difficulty's levels (ai_levels.h). To change how hard one is, change
 * its row: nothing else in the game repeats these numbers. */
#include "ai_levels.h"

typedef struct {
    const char *name, *about;
    unsigned char skill[2], fuse[2]; /* against the first opponent and the last */
    unsigned char distracted, window, sees, capped, luck;
    unsigned short life[2];
    unsigned char tricks[2];
} Level;

enum { BLIND, BOSSES, ALL }; /* who knows the player's face-down cards: BOSSES are those the disc lets */

static const Level levels[AI_LEVEL_COUNT] = {
    [AI_LEVEL_TOURNAMENT] = {
        "KaibaCorp Tournament",
        "Made for this edition: opponents play the strongest of their five cards, fuse rarely at first and get better every round.",
        {10, 90}, {6, 88}, 0, 5, BOSSES, 1, 0, {8000, 8000}, {0, 0}},
    [AI_LEVEL_STROLL] = {
        "Stroll in Cairo",
        "To learn or to relax: opponents start with 6000 life points, get distracted now and then and almost never fuse.",
        {0, 35}, {3, 25}, 25, 5, BLIND, 1, 0, {8000, 6000}, {0, 0}},
    [AI_LEVEL_APPRENTICE] = {
        "Magician's Apprentice",
        "A little easier than the tournament: opponents make a mistake here and there and fuse less.",
        {5, 60}, {5, 50}, 10, 5, BLIND, 1, 0, {8000, 8000}, {0, 0}},
    [AI_LEVEL_PRIEST] = {
        "Pharaoh's Priest",
        "Opponents plan their attacks from the start and fuse often. Won cards are 25% more likely to be rare ones.",
        {40, 95}, {25, 95}, 0, 5, BOSSES, 1, 25, {8000, 8000}, {0, 0}},
    [AI_LEVEL_SHADOW] = {
        "Shadow Realm",
        "Opponents choose among eight cards, not five, and fuse without limits. Better odds of rare cards.",
        {60, 100}, {45, 100}, 0, 8, BOSSES, 0, 50, {8000, 8000}, {0, 0}},
    [AI_LEVEL_NIGHTMARE] = {
        "Nitemare's Nightmare",
        "They look twenty cards ahead, know your face-down cards and never miss a fusion. The best odds of rare cards.",
        {100, 100}, {100, 100}, 0, 20, ALL, 0, 100, {8000, 8000}, {0, 0}},
    [AI_LEVEL_ANIME] = {
        "Anime Duel",
        "4000 life points each, as on television: short duels, where one good attack decides.",
        {25, 95}, {20, 95}, 0, 5, BOSSES, 1, 0, {4000, 4000}, {0, 0}},
    [AI_LEVEL_CHAIN] = {
        "Fusion Chain",
        "Every opponent fuses in every turn it can, from the first duel on.",
        {30, 95}, {100, 100}, 0, 5, BOSSES, 0, 25, {8000, 8000}, {0, 0}},
    [AI_LEVEL_EYE] = {
        "Millennium Eye",
        "They play fair with their hands, but see through your face-down cards, as Pegasus does.",
        {50, 95}, {15, 90}, 0, 5, ALL, 1, 25, {8000, 8000}, {0, 0}},
    [AI_LEVEL_HEART] = {
        "Heart of the Cards",
        "The opponents believe in their decks: they choose among the next twelve cards, not only the five in hand.",
        {30, 95}, {10, 90}, 0, 12, BOSSES, 1, 25, {8000, 8000}, {0, 0}},
    /* Its numbers come from the record against each opponent (ladder()). */
    [AI_LEVEL_LADDER] = {
        "Pharaoh's Ladder",
        "Follows your Free Duel record with each opponent: wins make it smarter and its prizes better, losses give you some air.",
        {40, 40}, {30, 30}, 0, 5, BOSSES, 1, 0, {8000, 8000}, {0, 0}},
    [AI_LEVEL_ROULETTE] = {
        "Millennium Roulette",
        "Another difficulty in every duel, told as it starts. You never know what the Millennium Items have chosen.",
        {10, 90}, {6, 88}, 0, 5, BOSSES, 1, 0, {8000, 8000}, {0, 0}},
    [AI_LEVEL_ORIGINAL] = {
        "Original (PS1)",
        "The opponents of the 1999 game, with their mistakes and their habit of peeking at the next cards of the deck.",
        {0, 0}, {0, 0}, 0, 5, BLIND, 0, 0, {8000, 8000}, {0, 0}},
    /* What limits its fusions is the shuffled deck, as it is the player's: no
     * most ATK, and nobody knows a card that is not on the table. The first
     * decks of the game fuse in four hands out of five, more than any deck the
     * player starts with: those opponents miss one now and then. */
    [AI_LEVEL_FAIR] = {
        "My Difficulty",
        "Your own odds: a shuffled deck, five cards, no peeking. They fuse in any turn, use magic when it pays and now and then set a trap for you.",
        {35, 95}, {50, 100}, 0, 5, BLIND, 0, 0, {8000, 8000}, {4, 30}},
};

static const unsigned char listed[] = {
    AI_LEVEL_TOURNAMENT, AI_LEVEL_FAIR, AI_LEVEL_STROLL, AI_LEVEL_APPRENTICE, AI_LEVEL_PRIEST, AI_LEVEL_SHADOW, AI_LEVEL_NIGHTMARE,
    AI_LEVEL_ANIME, AI_LEVEL_CHAIN, AI_LEVEL_EYE, AI_LEVEL_HEART, AI_LEVEL_LADDER, AI_LEVEL_ROULETTE,
    AI_LEVEL_ORIGINAL,
};

/* What the roulette may draw: every level whose rules stood by themselves
 * when it was made. One more here would change what a seed draws, and with it
 * the duels of every replay of the roulette. */
static const unsigned char drawn[] = {
    AI_LEVEL_TOURNAMENT, AI_LEVEL_STROLL, AI_LEVEL_APPRENTICE, AI_LEVEL_PRIEST, AI_LEVEL_SHADOW, AI_LEVEL_NIGHTMARE,
    AI_LEVEL_ANIME, AI_LEVEL_CHAIN, AI_LEVEL_EYE, AI_LEVEL_HEART,
};

/* By the disc's number: the campaign's order, with the tournament's nine from
 * Rex Raptor to Kaiba and Heishin, whom nobody beats at first, near the end. */
static const unsigned char stages[] = {
    0,                                      /* nobody */
    0, 4, 8, 6, 8, 10, 14, 90,              /* Simon, Teana, Jono, the three villagers, Seto, Heishin */
    14, 20, 26, 32, 38, 44, 50, 55, 60,     /* Rex, Weevil, Mai, Keith, Shadi, Bakura, Pegasus, Isis, Kaiba */
    55, 50, 50,                             /* Mage Soldier, Jono 2nd, Teana 2nd */
    62, 74, 62, 74, 62, 74, 62, 74, 62, 74, /* the five mages, each before its High Mage */
    80, 85, 88, 90, 94, 96, 98, 100,        /* Labyrinth Mage, Seto 2nd, Sebek, Neku, Heishin 2nd, Seto 3rd, DarkNite, Nitemare */
    70,                                     /* Duel Master K */
};

int AiLevels_Peeks(int duelist)
{
    return duelist == 8 || duelist == 15 || (duelist >= 35 && duelist <= 38);
}

static int known(int level) { return level >= 0 && level < AI_LEVEL_COUNT ? level : AI_LEVEL_TOURNAMENT; }

const char *AiLevels_Name(int level) { return levels[known(level)].name; }
const char *AiLevels_About(int level) { return levels[known(level)].about; }

int AiLevels_Listed(int at)
{
    return at >= 0 && at < (int)(sizeof(listed) / sizeof(listed[0])) ? listed[at] : -1;
}

int AiLevels_Stage(int duelist)
{
    return duelist >= 0 && duelist < (int)(sizeof(stages) / sizeof(stages[0])) ? stages[duelist] : 50;
}

static int within(int value, int low, int high) { return value < low ? low : value > high ? high : value; }
static int between(const unsigned char ends[2], int stage) { return ends[0] + (ends[1] - ends[0]) * stage / 100; }

/* The strongest fusion an opponent this far into the game may make. It keeps
 * a lucky hand of the first rounds from bringing a monster of the last ones;
 * tools/pc/torneio/gerar.py gives each deck partners for fusions under it. */
static int fusion_cap(int stage)
{
    int cap = 1600 + 25 * stage;
    return cap < 3500 ? cap : 0;
}

/* Six steps up a win and ten down a loss, from the middle of the ladder. */
static void ladder(AiProfile *out, int wins, int losses)
{
    int step = within(40 + 6 * within(wins, 0, 100) - 10 * within(losses, 0, 100), 0, 100);
    out->skill = step;
    out->fuse = step;
    out->window = 5 + within((step - 80) / 4, 0, 5);
    out->luck = step > 40 ? step - 40 : 0;
    out->life[1] = step < 20 ? 7000 : AI_LIFE_POINTS;
    if (step >= 80) out->cap = 0;
}

void AiLevels_Profile(AiProfile *out, int level, int stage, int peeks, int wins, int losses, unsigned seed)
{
    const Level *is;
    level = known(level);
    if (level == AI_LEVEL_ROULETTE)
        level = drawn[(seed ^ seed >> 11 ^ seed >> 22) % (sizeof(drawn) / sizeof(drawn[0]))];
    is = &levels[level];
    stage = within(stage, 0, 100);
    out->level = level;
    out->skill = between(is->skill, stage);
    out->fuse = between(is->fuse, stage);
    out->cap = is->capped ? fusion_cap(stage) : 0;
    out->distracted = is->distracted;
    out->window = is->window;
    out->sees = is->sees == ALL || (is->sees == BOSSES && peeks);
    out->luck = is->luck;
    out->life[0] = is->life[0];
    out->life[1] = is->life[1];
    out->tricks = between(is->tricks, stage);
    if (level == AI_LEVEL_LADDER) ladder(out, wins, losses);
}

int AiLevels_Roll(unsigned seed, unsigned turn, int question)
{
    /* A few rounds of mixing: neighbouring turns and questions must not give
       neighbouring answers. */
    unsigned n = seed ^ turn * 0x9E3779B1u ^ (unsigned)(question + 1) * 0x85EBCA77u;
    int i;
    for (i = 0; i < 2; i++) {
        n = (n ^ n >> 15) * 0x2C1B3C6Du;
        n = (n ^ n >> 12) * 0x297A2D39u;
    }
    return (int)((n ^ n >> 15) % 100);
}
