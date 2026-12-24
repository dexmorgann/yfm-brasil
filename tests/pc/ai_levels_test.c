/* Game > Difficulty's levels (src/pc/cards/ai_levels.c) and the hand its
 * opponents play (src/pc/cards/ai_planner.c), without the game. */
#ifdef NDEBUG
#undef NDEBUG
#endif
#include "pc/cards/ai_levels.h"
#include "pc/cards/ai_planner.c" /* its own functions too */
#include <assert.h>
#include <stdio.h>
#include <string.h>

/* --- the levels ----------------------------------------------------------- */

static void check_levels(void)
{
    int seen[AI_LEVEL_COUNT] = {0}, i, level, stage;
    AiProfile p, before;
    for (i = 0; (level = AiLevels_Listed(i)) >= 0; i++) {
        assert(level < AI_LEVEL_COUNT && !seen[level]);
        seen[level] = 1;
        assert(*AiLevels_Name(level) && *AiLevels_About(level));
    }
    assert(i == AI_LEVEL_COUNT && AiLevels_Listed(-1) == -1);
    assert(AiLevels_Listed(0) == AI_LEVEL_TOURNAMENT && AI_LEVEL_TOURNAMENT == 0); /* settings.txt's default */
    for (level = 0; level < AI_LEVEL_COUNT; level++) {
        for (stage = 0; stage <= 100; stage++) {
            AiLevels_Profile(&p, level, stage, 0, 0, 0, 7);
            assert(p.skill >= 0 && p.skill <= 100 && p.fuse >= 0 && p.fuse <= 100 && p.luck >= 0 && p.luck <= 100);
            assert(p.window >= 5 && p.window <= HM_HAND && p.life[0] >= 4000 && p.life[1] >= 4000);
            assert(level == AI_LEVEL_ROULETTE ? p.level != AI_LEVEL_ROULETTE : p.level == level);
            /* Never easier than the opponent before. */
            if (stage) assert(p.skill >= before.skill && p.fuse >= before.fuse && (!p.cap || p.cap >= before.cap));
            before = p;
        }
    }
    AiLevels_Profile(&p, 99, 0, 0, 0, 0, 0);
    assert(p.level == AI_LEVEL_TOURNAMENT);
}

/* The tournament, the default: five cards, no luck, the console's life
 * points; fusions rare in the first rounds and usual in the last. */
static void check_tournament(void)
{
    static const int order[] = {9, 10, 11, 12, 13, 14, 15, 16, 17}; /* Rex Raptor to Kaiba */
    AiProfile p;
    int i, last = -1;
    for (i = 0; i < 9; i++) {
        assert(AiLevels_Stage(order[i]) > last);
        last = AiLevels_Stage(order[i]);
        AiLevels_Profile(&p, AI_LEVEL_TOURNAMENT, last, AiLevels_Peeks(order[i]), 0, 0, 0);
        assert(p.window == 5 && !p.luck && !p.distracted && p.life[0] == AI_LIFE_POINTS && p.life[1] == AI_LIFE_POINTS);
        assert(p.sees == (order[i] == 15)); /* Pegasus reads minds, as on the disc */
    }
    AiLevels_Profile(&p, AI_LEVEL_TOURNAMENT, AiLevels_Stage(9) - 3, 0, 0, 0, 0);
    assert(p.fuse >= 5 && p.fuse <= 20 && p.cap && p.cap <= 2000);
    AiLevels_Profile(&p, AI_LEVEL_TOURNAMENT, AiLevels_Stage(38), 1, 0, 0, 0);
    assert(p.fuse >= 80 && !p.cap && p.skill >= AI_SKILL_TRAPS && p.sees);
    assert(AiLevels_Stage(1) == 0 && AiLevels_Stage(38) == 100 && AiLevels_Stage(1000) == 50);
}

static void check_special_levels(void)
{
    AiProfile p, q;
    int drawn[AI_LEVEL_COUNT] = {0}, kinds = 0, i;
    unsigned seed;
    AiLevels_Profile(&p, AI_LEVEL_LADDER, 60, 0, 0, 0, 0);
    AiLevels_Profile(&q, AI_LEVEL_LADDER, 0, 0, 0, 0, 0);
    assert(p.skill == 40 && q.skill == 40); /* everyone starts on the same step */
    AiLevels_Profile(&q, AI_LEVEL_LADDER, 60, 0, 5, 0, 0);
    assert(q.skill == 70 && q.luck == 30 && q.window == 5);
    AiLevels_Profile(&q, AI_LEVEL_LADDER, 60, 0, 60000, 0, 0);
    assert(q.skill == 100 && q.window == 10 && !q.cap);
    AiLevels_Profile(&q, AI_LEVEL_LADDER, 60, 0, 0, 60000, 0);
    assert(q.skill == 0 && !q.fuse && !q.luck && q.life[1] < AI_LIFE_POINTS);
    for (seed = 1; seed < 4000; seed++) {
        AiLevels_Profile(&p, AI_LEVEL_ROULETTE, 30, 0, 0, 0, seed * 1103515245u + 12345u);
        AiLevels_Profile(&q, AI_LEVEL_ROULETTE, 30, 0, 0, 0, seed * 1103515245u + 12345u);
        assert(p.level == q.level && p.fuse == q.fuse);
        drawn[p.level]++;
    }
    assert(!drawn[AI_LEVEL_ROULETTE] && !drawn[AI_LEVEL_LADDER] && !drawn[AI_LEVEL_ORIGINAL]);
    for (i = 0; i < AI_LEVEL_COUNT; i++) if (drawn[i]) { kinds++; assert(drawn[i] > 250 && drawn[i] < 550); }
    assert(kinds == 10);
}

/* The person's own: the player's odds for every opponent, from the first to
 * the last. Only the deck, the skill and the five cards tell them apart. */
static void check_fair(void)
{
    AiProfile p;
    int duelist, level;
    for (level = 0; level < AI_LEVEL_COUNT; level++) for (duelist = 0; duelist <= 100; duelist += 10) {
        AiLevels_Profile(&p, level, duelist, 0, 3, 9, 77);
        assert(level == AI_LEVEL_FAIR ? p.tricks >= 4 && p.tricks <= 30 : !p.tricks);
    }
    for (duelist = 1; duelist <= 39; duelist++) {
        AiLevels_Profile(&p, AI_LEVEL_FAIR, AiLevels_Stage(duelist), AiLevels_Peeks(duelist), 3, 9, 77);
        assert(p.level == AI_LEVEL_FAIR && p.window == 5 && !p.sees && p.fuse >= 50 && !p.cap && !p.distracted);
        assert(p.skill >= AI_SKILL_SPELLS && !p.luck && p.life[0] == AI_LIFE_POINTS && p.life[1] == AI_LIFE_POINTS);
    }
}

static void check_rolls(void)
{
    int question, times, low, both;
    unsigned seed, turn;
    for (question = AI_ROLL_FUSE; question <= AI_ROLL_TRICK; question++) {
        for (times = low = both = 0, seed = 0; seed < 500; seed++) for (turn = 0; turn < 40; turn++) {
            int n = AiLevels_Roll(seed * 1103515245u, turn << 8 | turn, question);
            assert(n >= 0 && n < 100 && n == AiLevels_Roll(seed * 1103515245u, turn << 8 | turn, question));
            times++;
            low += n < 15;
            both += n < 15 && AiLevels_Roll(seed * 1103515245u, (turn + 1) << 8 | (turn + 1), question) < 15;
        }
        assert(low > times * 14 / 100 && low < times * 16 / 100);        /* 15 in 100 is 15 in 100 */
        assert(both > times * 15 / 1000 && both < times * 30 / 1000);    /* and says nothing of the next turn */
    }
}

/* --- the hand -------------------------------------------------------------- */

enum { STRONG = 1, EVEN, STURDY, WEAK, WALL, TITAN, PARTNER_A, PARTNER_B, FUSED, BOTH_WEAK, TRIPLE, SWORD, RAIGEKI,
       TRAP_1500, TRAP_ANY, BURN, SLAYER, BLADE, HAMMER, CONTROLLER, CYLINDER, RITE, ECHO, PACT, GIFT, CARDS };
/* id, effect, type, attack, defense, star, star2, flags, worth, zone */
static const HmCard cards[CARDS] = {
    [STRONG] = {STRONG, STRONG, 1, 1800, 1000, 1, 2, 0, 0, 0},
    [EVEN] = {EVEN, EVEN, 1, 1800, 1500, 1, 2, 0, 0, 0},
    [STURDY] = {STURDY, STURDY, 1, 1200, 2600, 1, 2, 0, 0, 0},
    [WEAK] = {WEAK, WEAK, 2, 500, 400, 3, 4, 0, 0, 0},
    [WALL] = {WALL, WALL, 3, 0, 3000, 5, 6, 0, 0, 0},
    [TITAN] = {TITAN, TITAN, 4, 2700, 2500, 7, 8, 0, 0, 0},
    [PARTNER_A] = {PARTNER_A, PARTNER_A, 5, 900, 900, 1, 3, 0, 0, 0},
    [PARTNER_B] = {PARTNER_B, PARTNER_B, 6, 800, 700, 1, 3, 0, 0, 0},
    [FUSED] = {FUSED, FUSED, 7, 2400, 2000, 2, 4, 0, 0, 0},         /* A + B */
    [BOTH_WEAK] = {BOTH_WEAK, BOTH_WEAK, 7, 950, 950, 2, 4, 0, 0, 0}, /* A + WEAK: hardly worth it */
    [TRIPLE] = {TRIPLE, TRIPLE, 7, 3000, 2500, 2, 4, 0, 0, 0},      /* A + B + WEAK */
    [SWORD] = {SWORD, 657 - 1, 23, 0, 0, 0, 0, 0, 0, 0},
    [RAIGEKI] = {RAIGEKI, 337, 20, 0, 0, 0, 0, 0, 0, 0},
    [TRAP_1500] = {TRAP_1500, 683, 21, 0, 0, 0, 0, 0, 0, 0},
    [TRAP_ANY] = {TRAP_ANY, 686, 21, 0, 0, 0, 0, 0, 0, 0},
    [BURN] = {BURN, 347, 20, 0, 0, 0, 0, 0, 0, 0},
    [SLAYER] = {SLAYER, SLAYER, 1, 1700, 1000, 1, 2, 0, 0, 0},      /* and 500 for each of TITAN's type */
    [BLADE] = {BLADE, 301, 23, 0, 0, 0, 0, 0, 0, 0},                /* 800 ATK, to type 1 */
    [HAMMER] = {HAMMER, 337, 20, 0, 0, 0, 0, 0, 0, 0},              /* destroys the strongest alone */
    [CONTROLLER] = {CONTROLLER, 349, 20, 0, 0, 0, 0, 0, 0, 0},      /* puts the strongest in defense */
    [CYLINDER] = {CYLINDER, 690, 21, 0, 0, 0, 0, 0, 0, 0},          /* stops any attack */
    [RITE] = {RITE, 670, 22, 0, 0, 0, 0, 0, 0, 0},
    [ECHO] = {ECHO, 347, 20, 0, 0, 0, 0, 0, 0, 0},                  /* 1000 of damage, and what it says of itself */
    [PACT] = {PACT, 0, 20, 0, 0, 0, 0, 0, 0, 0},                    /* 1000 to the opponent, 500 to its own side */
    [GIFT] = {GIFT, 0, 20, 0, 0, 0, 0, 0, 0, 0},                    /* 5000 for the opponent */
};
static HmCard card(int id) { return id > 0 && id < CARDS ? cards[id] : cards[0]; }
static int pair(int a, int b, int x, int y) { return (a == x && b == y) || (a == y && b == x); }
static int fusion(int a, int b)
{
    return pair(a, b, PARTNER_A, PARTNER_B) ? FUSED : pair(a, b, PARTNER_A, WEAK) ? BOTH_WEAK :
        pair(a, b, FUSED, WEAK) ? TRIPLE : 0;
}
static int equip(int sword, int monster)
{
    return (sword == SWORD && monster > 0 && monster < SWORD) || (sword == BLADE && cards[monster].type == 1);
}
static int terrain(int type, int field)
{
    if (field == 6) return type == 4 || type == 7 ? 500 : 0;
    return field == 1 && type == 2 ? 500 : field == 1 && type == 1 ? -500 : 0;
}
static HmRite can_do;   /* what the ritual card does now: result 0 for nothing */
static int rite(int id, HmRite *out) { assert(id == RITE); *out = can_do; return can_do.result != 0; }
static int ritual(int id) { HmRite any; return rite(id, &any); }
static int effects(int id, HmEffect *out)
{
    if (id != SLAYER) return 0;
    out[0] = (HmEffect){.when = HM_WHEN_FACE_UP, .action = HM_DO_BOOST, .target = HM_TARGET_SELF, .attack = 500,
                        .each = HM_EACH_OPPONENT, .each_of = 4 + 1};
    return 1;
}
static void boost(int sword, int monster, int *attack, int *defense)
{
    (void)monster;
    *attack = sword == BLADE ? 800 : 500;
    *defense = sword == BLADE ? 0 : 500;
}
static int by_itself(int id, HmEffect *out, int *alone)
{
    *alone = id == HAMMER || id == CONTROLLER || id == PACT || id == GIFT;
    if (id == ECHO) {
        out[0] = (HmEffect){.action = HM_DO_MAGIC, .card = ECHO};
        out[1] = (HmEffect){.action = HM_DO_DESTROY, .target = HM_TARGET_ALL, .of = 1 + 1};
        out[2] = (HmEffect){.action = HM_DO_HEAL, .amount = 300, .conds = 1};
        return 3;
    }
    if (id == PACT) {
        out[0] = (HmEffect){.action = HM_DO_DAMAGE, .target = HM_TARGET_OPPONENT, .amount = 1000};
        out[1] = (HmEffect){.action = HM_DO_DAMAGE, .target = HM_TARGET_OWN, .amount = 500};
        return 2;
    }
    if (!*alone) return 0;
    if (id == GIFT) {
        out[0] = (HmEffect){.action = HM_DO_HEAL, .target = HM_TARGET_OPPONENT, .amount = 5000};
        return 1;
    }
    out[0] = (HmEffect){.action = id == HAMMER ? HM_DO_DESTROY : HM_DO_DEFENSE, .target = HM_TARGET_OPPONENT, .which = HM_WHICH_STRONGEST};
    return 1;
}
static int stops(int id) { return id == TRAP_1500 ? 1500 : id == TRAP_ANY || id == CYLINDER ? 9999 : 0; }
static const HmRules rules = {card, fusion, equip, terrain, ritual, effects, boost, by_itself, stops, rite};
/* The disc's cards alone, for which the last four say nothing new. */
static const HmRules disc = {card, fusion, equip, terrain, ritual, 0, 0, 0, 0, 0};

static HmBoard board(const int *hand, int count)
{
    HmBoard b;
    int i;
    memset(&b, 0, sizeof b);
    b.lp = b.max_lp = b.enemy_lp = 8000;
    b.spellbinding = 500;
    b.shadow_spell = 1000;
    b.hand_count = count;
    for (i = 0; i < count; i++) b.hand[i] = card(hand[i]);
    return b;
}
static void own(HmBoard *b, int zone, int id) { b->own[zone] = card(id); b->own[zone].zone = zone + 1; }
static HmOptions options(void)
{
    HmOptions o = {1, 1, 1, 1, 1, 1, 1, 4, 6000, 40, 150, 1, 1, 1, 1};
    return o;
}
/* The card played, by its id; the whole decision in *out. */
static int played(const HmBoard *b, const HmOptions *o, const AiTurn *turn, HmDecision *out)
{
    *out = AiPlanner_Hand(b, o, &rules, turn);
    assert(out->result == 1 && out->selection[0] >= 11 && out->selection[0] < 11 + b->hand_count);
    return b->hand[out->selection[0] - 11].id;
}
#define HAND(...) board((const int[]){__VA_ARGS__}, (int)(sizeof((const int[]){__VA_ARGS__}) / sizeof(int)))

static void check_strongest(void)
{
    const AiTurn plain = {0, 0, 0, 1, 1, 0, 0};
    HmOptions o = options();
    HmDecision d;
    HmBoard b = HAND(WEAK, PARTNER_A, STRONG, PARTNER_B, STURDY);
    assert(played(&b, &o, &plain, &d) == STRONG && !d.selection[1] && d.selection[6] == 1 && d.selection[8] == 1);
    /* The next free zone. */
    own(&b, 0, WEAK);
    assert(played(&b, &o, &plain, &d) == STRONG && d.selection[6] == 2);
    b = HAND(STRONG, EVEN, WEAK, WEAK, WEAK);
    assert(played(&b, &o, &plain, &d) == EVEN);        /* as much ATK, more DEF */
    b = HAND(WEAK, WALL, PARTNER_A, PARTNER_B, WEAK);
    assert(played(&b, &o, &plain, &d) == WALL);        /* 0/3000 is stronger than 900/900 */
    b = HAND(WEAK, WALL, STURDY, TITAN, STRONG);
    assert(played(&b, &o, &plain, &d) == TITAN);
    /* On a field that favours the weak one: 500 + 500 against 1800 - 500. */
    b = HAND(WEAK, WEAK, STRONG, WEAK, WEAK);
    b.terrain = 1;
    assert(played(&b, &o, &plain, &d) == STRONG);
    b = HAND(WEAK, PARTNER_A, PARTNER_B, WEAK, WEAK);
    b.terrain = 1;
    assert(played(&b, &o, &plain, &d) == WEAK);        /* 1000 now, over 900 */
    /* A distracted opponent plays another of its monsters, never the best. */
    {
        AiTurn slip = plain;
        b = HAND(WEAK, PARTNER_A, STRONG, PARTNER_B, STURDY);
        for (slip.slip = 1; slip.slip < 30; slip.slip++) assert(played(&b, &o, &slip, &d) != STRONG);
        b = HAND(STRONG);
        slip.slip = 3;
        assert(played(&b, &o, &slip, &d) == STRONG);   /* nothing else to play */
    }
}

static void check_fusions(void)
{
    AiTurn turn = {0, 0, 0, 1, 1, 0, 0};
    HmOptions o = options();
    HmDecision d;
    HmBoard b = HAND(WEAK, PARTNER_A, STRONG, WEAK, PARTNER_B);
    assert(played(&b, &o, &turn, &d) == STRONG);       /* not this turn */
    turn.cards = 2;
    d = AiPlanner_Hand(&b, &o, &rules, &turn);
    assert(d.result == 1 && d.selection[0] == 12 && d.selection[1] == 15 && !d.selection[2]); /* A + B, 2400 */
    turn.cap = 2000;                                    /* more than this opponent may make */
    assert(played(&b, &o, &turn, &d) == STRONG && !d.selection[1]);
    b.terrain = 6;                                      /* where it would have 2900: 500 of them are the place's */
    turn.cap = 2399;
    assert(played(&b, &o, &turn, &d) == STRONG && !d.selection[1]);
    turn.cap = 2400;
    d = AiPlanner_Hand(&b, &o, &rules, &turn);
    assert(d.selection[0] == 12 && d.selection[1] == 15 && !d.selection[2]);
    b.terrain = 0;
    turn.cap = 0;
    turn.cards = 3;
    d = AiPlanner_Hand(&b, &o, &rules, &turn);
    assert(d.selection[2] && !d.selection[3]);          /* A + B + WEAK, 3000 */
    assert(d.selection[0] != d.selection[1] && d.selection[1] != d.selection[2] && d.selection[0] != d.selection[2]);
    /* 950 is no better than 900 with a card more. */
    b = HAND(WEAK, PARTNER_A);
    assert(played(&b, &o, &turn, &d) == PARTNER_A && !d.selection[1]);
    /* One equip a stack. */
    b = HAND(STRONG, SWORD, SWORD, SWORD, WEAK);
    turn.cards = 5;
    d = AiPlanner_Hand(&b, &o, &rules, &turn);
    assert(d.selection[0] == 11 && d.selection[1] && !d.selection[2]);
    /* With a monster in play: only when it answers something. */
    b = HAND(PARTNER_B, WEAK, WEAK);
    own(&b, 2, PARTNER_A);
    turn.cards = 2;
    assert(played(&b, &o, &turn, &d) == PARTNER_B && d.selection[6] == 1 && d.selection[8] == 1);
    b.enemy[0] = card(EVEN);
    d = AiPlanner_Hand(&b, &o, &rules, &turn);
    assert(d.selection[0] == 11 && !d.selection[8] && d.selection[6] == 3); /* onto the third zone, face up */
}

static void check_full_field(void)
{
    AiTurn turn = {0, 0, 0, 1, 1, 0, 0};
    HmOptions o = options();
    HmDecision d;
    HmBoard b = HAND(WEAK, STRONG, WEAK);
    int i;
    for (i = 0; i < 5; i++) own(&b, i, i == 3 ? WEAK : TITAN);
    assert(played(&b, &o, &turn, &d) == STRONG && d.selection[6] == 4 && d.selection[8] == 1);
    /* What would fuse by itself on the way down is left for a turn that fuses. */
    own(&b, 3, PARTNER_A);
    b.hand[1] = card(PARTNER_B);
    b.hand[2] = card(TRAP_ANY);
    assert(played(&b, &o, &turn, &d) == TRAP_ANY);
    turn.cards = 2;
    assert(played(&b, &o, &turn, &d) == PARTNER_B && d.selection[6] == 4 && !d.selection[8]);
    /* With only monsters in hand one must come down: the least harm. */
    b.hand[1] = b.hand[2] = card(WEAK);
    own(&b, 3, STRONG);
    turn.cards = 0;
    assert(played(&b, &o, &turn, &d) == WEAK && d.selection[6] == 4);
    /* Nothing better to put there: the trap goes down instead. */
    b = HAND(WEAK, TRAP_ANY, WEAK);
    for (i = 0; i < 5; i++) own(&b, i, TITAN);
    turn.cards = 0;
    assert(played(&b, &o, &turn, &d) == TRAP_ANY && d.selection[6] == 6 && d.selection[8] == 1);
}

static void check_defense(void)
{
    AiTurn turn = {0, 0, 0, 1, 0, 0, 0};
    HmOptions o = options();
    HmDecision d;
    HmBoard b = HAND(STRONG, WEAK, STURDY, WALL, WEAK);
    b.enemy[1] = card(TITAN);
    assert(played(&b, &o, &turn, &d) == WALL);          /* only 3000 DEF stops 2700 ATK */
    b.enemy[1] = (HmCard){.id = -1, .flags = HM_DOWN};  /* it does not know what that is: no reason to hold back */
    assert(played(&b, &o, &turn, &d) == STRONG);
    b.enemy[1] = card(TITAN);
    turn.walls = 0;
    assert(played(&b, &o, &turn, &d) == STRONG);        /* one that does not know better */
    turn.walls = 1;
    b.enemy[2] = card(WEAK);                            /* something it can beat this very turn */
    assert(played(&b, &o, &turn, &d) == STRONG);
    b.enemy[2] = card(0);
    b.hand[3] = card(TRAP_1500);                        /* no wall, a trap that is too small */
    turn.traps = 1;
    assert(played(&b, &o, &turn, &d) == STRONG);
    b.hand[1] = card(TRAP_ANY);
    assert(played(&b, &o, &turn, &d) == TRAP_ANY && d.selection[6] == 6 && d.selection[8] == 1);
    b.back[0] = card(TRAP_1500);                        /* one is set already */
    assert(played(&b, &o, &turn, &d) == STRONG);
    b.back[0] = card(0);
    b.enemy[3] = card(TITAN);                           /* a second attacker, and nobody behind the trap */
    assert(played(&b, &o, &turn, &d) == STRONG);
    own(&b, 0, WEAK);
    assert(played(&b, &o, &turn, &d) == TRAP_ANY);
    b.enemy_pinned = 1;                                 /* nothing attacks next turn */
    assert(played(&b, &o, &turn, &d) == STRONG);
}

static void check_magic(void)
{
    AiTurn turn = {0, 0, 0, 1, 1, 0, 0};
    HmOptions o = options();
    HmDecision d;
    HmBoard b = HAND(STRONG, RAIGEKI, WEAK);
    assert(played(&b, &o, &turn, &d) == STRONG);        /* nothing to clear */
    b.enemy[0] = b.enemy[1] = card(TITAN);
    assert(played(&b, &o, &turn, &d) == RAIGEKI && !d.selection[8]);
    o.spells = 0;                                       /* it does not know when */
    assert(played(&b, &o, &turn, &d) != RAIGEKI);
    o.spells = 1;
    b = HAND(STRONG, BURN);
    b.enemy_lp = 900;
    b.enemy[0] = card(TITAN);
    assert(played(&b, &o, &turn, &d) == BURN);          /* 1000 damage wins the duel */
    b = HAND(RAIGEKI, SWORD);                           /* no monster at all: whatever can be put down */
    d = AiPlanner_Hand(&b, &o, &rules, &turn);
    assert(d.result == 1);
    b = HAND(RAIGEKI);
    b.hand_count = 0;
    assert(!AiPlanner_Hand(&b, &o, &rules, &turn).result);

    /* My Difficulty: an empty field is no reason to keep the card that
       destroys the fusion that emptied it. It comes before the trap, the wall
       and the damage; without `clears`, the trap was set. */
    b = HAND(STRONG, TRAP_ANY, RAIGEKI);
    b.enemy[2] = card(TITAN);
    assert(played(&b, &o, &turn, &d) == TRAP_ANY);
    turn.clears = 1;
    assert(played(&b, &o, &turn, &d) == RAIGEKI && !d.selection[8] && d.selection[6] == 6);
    b = HAND(STRONG, TRAP_ANY, RAIGEKI, WALL, BURN);
    b.enemy[2] = card(TITAN);
    assert(played(&b, &o, &turn, &d) == RAIGEKI && !d.selection[8] && d.selection[6] == 6);
    b.back[0] = card(TRAP_1500);
    assert(played(&b, &o, &turn, &d) == RAIGEKI && d.selection[6] == 7);
    for (int i = 0; i < 5; i++) b.back[i] = card(TRAP_1500);
    assert(played(&b, &o, &turn, &d) == RAIGEKI && d.selection[6] == 6);
    b = HAND(RAIGEKI, BURN, SWORD);                     /* nor is a hand without monsters */
    b.enemy[2] = card(TITAN);
    assert(played(&b, &o, &turn, &d) == RAIGEKI);
    b = HAND(STRONG, PARTNER_A, PARTNER_B, WEAK, RAIGEKI);
    b.enemy[2] = card(TITAN);
    turn.cards = 3;
    assert(played(&b, &o, &turn, &d) != RAIGEKI && d.selection[2]);  /* a fusion that beats it is better */
    turn.cards = 0;
    b.enemy[2] = card(PARTNER_A);                       /* nothing the hand cannot beat: kept for later */
    assert(played(&b, &o, &turn, &d) == STRONG);
    b = HAND(PARTNER_B, RAIGEKI);                       /* nor is it spent over 100 ATK */
    b.enemy[2] = card(PARTNER_A);
    assert(played(&b, &o, &turn, &d) == PARTNER_B);
    b.enemy[2].id = -1;                                 /* a face-down card is not known to be strong */
    b.enemy[2].flags = HM_DOWN;
    b.enemy[2].attack = b.enemy[2].defense = 0;
    assert(played(&b, &o, &turn, &d) == PARTNER_B);
}

/* A monster of the opponent's in attack, or a hidden one of ours. */
static void foe(HmBoard *b, int zone, int id) { b->enemy[zone] = card(id); b->enemy[zone].zone = zone + 1; }
static void hidden(HmBoard *b, int zone, int id) { own(b, zone, id); b->own[zone].flags |= HM_DOWN; }

static void check_tricks(void)
{
    AiTurn turn = {4, 0, 0, 1, 1, 1, 1};
    HmOptions o = options();
    HmDecision d;
    HmBoard b = HAND(WEAK, PARTNER_A, PARTNER_B, STRONG, SWORD);

    /* The ambush: 1800 for a 900, face down, though the hand has a fusion. */
    foe(&b, 1, PARTNER_A);
    assert(played(&b, &o, &turn, &d) == STRONG && !d.selection[1] && d.selection[6] == 1 && d.selection[8] == 1);
    turn.tricks = 0;
    assert(played(&b, &o, &turn, &d) != STRONG && d.selection[1]);
    turn.tricks = 1;
    b.enemy[1].flags |= HM_DEFENSE;                     /* one that is not going to attack is attacked */
    assert(played(&b, &o, &turn, &d) != STRONG);
    b.enemy[1].flags = 0;
    foe(&b, 2, STRONG);                                 /* and none for what is as strong, or stronger */
    assert(d.selection[1] && played(&b, &o, &turn, &d) != STRONG);
    memset(&b.enemy[2], 0, sizeof b.enemy[2]);
    own(&b, 0, STRONG);                                 /* nor when the fight is already won */
    assert(played(&b, &o, &turn, &d) != STRONG);

    /* The field's side of it: left as it is, unless it has been seen, is in
       defense, has played, or could win the duel. */
    b = HAND(WEAK);
    foe(&b, 1, PARTNER_A);
    hidden(&b, 3, STRONG);
    assert(AiPlanner_Lure(&b, &o, &rules) == 3);
    b.enemy_lp = 900;
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    b.enemy_lp = 8000;
    b.own[3].flags = 0;
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    b.own[3].flags = HM_DOWN | HM_USED;
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    b.own[3].flags = HM_DOWN | HM_DEFENSE;
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    b.own[3].flags = HM_DOWN;
    b.pinned = 1;
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    b.pinned = 0;
    b.enemy_pinned = 1;
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    b.enemy_pinned = 0;
    own(&b, 0, EVEN);                                   /* two that win the fight win it now */
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    memset(&b.own[0], 0, sizeof b.own[0]);
    b.enemy[1].attack = 700;                            /* and 1100 of damage is worth more than waiting */
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    b.enemy[1].attack = 900;
    b.enemy[1].star = 9;                                /* a star that makes up for it */
    b.own[3].star = 10;
    assert(Hm_StarBonus(9, 10) || AiPlanner_Lure(&b, &o, &rules) == 3);

    /* The bait: a 500 stays in attack before the trap that stops a 2700, and
       only while that is the one attack there can be. */
    b = HAND(WEAK);
    foe(&b, 1, TITAN);
    hidden(&b, 2, WEAK);
    hidden(&b, 4, PARTNER_A);
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    b.back[0] = card(TRAP_1500);
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    b.back[1] = card(TRAP_ANY);
    assert(AiPlanner_Lure(&b, &o, &rules) == 4);
    foe(&b, 0, WEAK);
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);

    /* The false trap: what does nothing now, while this side holds the field. */
    b = HAND(STRONG, RAIGEKI, SWORD);
    own(&b, 0, TITAN);
    foe(&b, 1, STRONG);
    b.enemy[1].flags |= HM_DEFENSE;
    turn.tricks = 2;
    o.spells = 1;
    assert(played(&b, &o, &turn, &d) == STRONG);        /* Raigeki does something: it is no false trap */
    memset(&b.hand[1], 0, sizeof b.hand[1]);
    b.hand[1] = (HmCard){RAIGEKI, 331, 20, 0, 0, 0, 0, 0, 0, 0}; /* a field card that helps nobody */
    assert(played(&b, &o, &turn, &d) == RAIGEKI && d.selection[8] == 1 && d.selection[6] == 6);
    turn.tricks = 1;
    assert(played(&b, &o, &turn, &d) == STRONG);
    turn.tricks = 2;
    b.back[2] = card(TRAP_1500);
    assert(played(&b, &o, &turn, &d) == STRONG);        /* there is something to fear already */
    memset(&b.back[2], 0, sizeof b.back[2]);
    foe(&b, 2, TITAN);
    b.enemy[2].attack = 2800;
    assert(played(&b, &o, &turn, &d) != RAIGEKI);       /* and this is no time for games */
}

/* What a card of a mod does is read from its data, not from the disc's card
 * it passes for: an equip by its own bonus, a magic card by its own effects, a
 * trap by the attacks it stops, and a monster by what it gains on this field. */
static void check_cards_of_a_mod(void)
{
    AiTurn turn = {2, 0, 0, 1, 1, 0, 0};
    HmOptions o = options();
    HmDecision d;
    HmBoard b = HAND(SWORD, STRONG, BLADE, WEAK);
    int target, first;
    d = AiPlanner_Hand(&b, &o, &rules, &turn);
    assert(d.selection[0] == 12 && d.selection[1] == 13 && !d.selection[2]);   /* 2600 over 2300 */
    d = AiPlanner_Hand(&b, &o, &disc, &turn);
    assert(d.selection[0] == 12 && d.selection[1] == 11);                      /* the same, for all the disc knows */
    b = HAND(WEAK);
    b.back[1] = card(BLADE);
    own(&b, 0, WEAK);
    own(&b, 2, STRONG);
    own(&b, 3, EVEN);
    foe(&b, 1, TITAN);
    b.enemy[1].attack = 2550;                           /* 2600 beats it; 2300 would not */
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.result == 2 && d.selection[9] == 7 && d.selection[10] >= 3 && d.selection[10] <= 4);

    /* The one that fights the dragons is as strong as what it sees makes it. */
    b = HAND(STRONG, SLAYER, WEAK);
    turn.cards = 0;
    assert(played(&b, &o, &turn, &d) == STRONG);
    foe(&b, 0, TITAN);
    foe(&b, 1, TITAN);
    assert(played(&b, &o, &turn, &d) == SLAYER);        /* 2700 */
    b.enemy[0].flags = b.enemy[1].flags = HM_DOWN;      /* nobody has seen them */
    b.enemy[0].id = b.enemy[1].id = -1;
    assert(played(&b, &o, &turn, &d) == STRONG);

    /* One monster destroyed, the strongest: worth that one, not all three. */
    b = HAND(HAMMER, WEAK);
    foe(&b, 0, WEAK);
    foe(&b, 1, TITAN);
    foe(&b, 2, STRONG);
    assert(spell(&b, &o, &rules, card(HAMMER), &target, &first) == 2700 + 600);
    assert(spell(&b, &o, &disc, card(HAMMER), &target, &first) == 500 + 2700 + 1800 + 3 * 600);
    assert(destroys(&b, &rules, card(HAMMER), 1) && !destroys(&b, &rules, card(HAMMER), 2));
    assert(played(&b, &o, &turn, &d) == HAMMER && !d.selection[8]);
    turn.clears = 1;                                    /* My Difficulty, with 2700 against 500 */
    assert(played(&b, &o, &turn, &d) == HAMMER && !d.selection[8]);
    memset(&b.enemy[1], 0, sizeof b.enemy[1]);
    memset(&b.enemy[2], 0, sizeof b.enemy[2]);
    assert(played(&b, &o, &turn, &d) == WEAK);          /* not for a 500 */
    turn.clears = 0;

    /* A card that plays itself again plays the disc's effect of it, once; it
       destroys on both sides, and what may not happen counts for half. */
    b = HAND(ECHO);
    b.lp = 2000;
    foe(&b, 0, STRONG);
    foe(&b, 1, TITAN);
    assert(spell(&b, &o, &rules, card(ECHO), &target, &first) == 2 * 4000 + (1800 + 600) + 300 * 3 / 2);
    own(&b, 4, STRONG);
    assert(spell(&b, &o, &rules, card(ECHO), &target, &first) == 2 * 4000 + 300 * 3 / 2);

    /* 1800 for 2700/1000 only once it is turned to defense: before the
       attack, and only while it stands in the way. */
    b = HAND(WEAK);
    b.back[4] = card(CONTROLLER);
    own(&b, 1, STRONG);
    foe(&b, 3, TITAN);
    b.enemy[3].defense = 1000;
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.result == 2 && d.selection[9] == 10 && d.selection[10] == 10);
    b.back[4] = card(0);
    b.enemy[3].flags = HM_DEFENSE;
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.result == 2 && d.selection[9] == 2 && d.selection[10] == 59);
    b.back[4] = card(CONTROLLER);
    assert(!spell(&b, &o, &rules, card(CONTROLLER), &target, &first)); /* it is there already */
    b.enemy[3].flags = 0;
    b.enemy[3].defense = 2500;                          /* and 1800 does not beat 2500 */
    assert(!spell(&b, &o, &rules, card(CONTROLLER), &target, &first));

    /* The trap that turns an attack back is set as one that destroys is, and
       after it: what stops the attack and ends the attacker is better. */
    turn.traps = 1;
    b = HAND(STRONG, CYLINDER, WEAK);
    b.enemy[1] = card(TITAN);
    assert(played(&b, &o, &turn, &d) == CYLINDER && d.selection[6] == 6 && d.selection[8] == 1);
    b.hand[2] = card(TRAP_ANY);
    assert(played(&b, &o, &turn, &d) == TRAP_ANY);
    b = HAND(WEAK);                                     /* and is good for the bait */
    foe(&b, 1, TITAN);
    hidden(&b, 2, WEAK);
    b.back[1] = card(CYLINDER);
    assert(AiPlanner_Lure(&b, &o, &rules) == 2 && AiPlanner_Lure(&b, &o, &disc) == -1);
}

/* What ends the duel this turn is played before all else: before a card is
 * kept for a stronger monster, and before a trick, a wall or a trap. */
static void check_wins(void)
{
    AiTurn turn = {0, 0, 0, 1, 1, 1, 0};
    HmOptions o = options();
    HmDecision d;
    HmBoard b = HAND(WEAK, HAMMER);
    int target, first;

    /* The one monster in the way is worth the card that destroys it when the
       attack behind it is the last. */
    own(&b, 0, TRIPLE);
    foe(&b, 1, TITAN);
    assert(played(&b, &o, &turn, &d) == WEAK);
    b.enemy_lp = 3000;
    assert(played(&b, &o, &turn, &d) == HAMMER && !d.selection[8] && d.selection[6] == 6);
    b.hand[1] = card(RAIGEKI);
    assert(played(&b, &o, &turn, &d) == RAIGEKI && !d.selection[8]);
    b.pinned = 1;                                       /* held by the Swords, nobody attacks */
    assert(played(&b, &o, &turn, &d) == WEAK);
    b.pinned = 0;
    b.own[0].flags = HM_USED;
    assert(played(&b, &o, &turn, &d) == WEAK);
    b.own[0].flags = 0;
    foe(&b, 2, PARTNER_A);
    b.hand[1] = card(HAMMER);                           /* the second still stands there */
    assert(spell(&b, &o, &rules, card(HAMMER), &target, &first) < HM_WIN);
    b.hand[1] = card(RAIGEKI);
    assert(played(&b, &o, &turn, &d) == RAIGEKI);
    o.spells = 0;                                       /* it does not know how */
    assert(played(&b, &o, &turn, &d) == WEAK);
    o.spells = 1;

    /* The damage the attacks finish: 1000, and 1800 more. */
    b = HAND(WEAK, BURN);
    own(&b, 0, TITAN);
    foe(&b, 1, PARTNER_A);
    b.enemy_lp = 2800;
    assert(played(&b, &o, &turn, &d) == BURN && !d.selection[8]);
    b.enemy_lp = 2900;
    assert(spell(&b, &o, &rules, card(BURN), &target, &first) == 4000 && !first);
    b.back[3] = card(BURN);                             /* from the back row too, before the attack */
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.selection[9] == 1);
    b.enemy_lp = 2800;
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.selection[9] == 9 && d.score > WINNING);
    b.back[3] = card(RAIGEKI);
    b.enemy_lp = 2700;
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.selection[9] == 9 && d.score > WINNING);
    b.back[3] = (HmCard){RAIGEKI, 336, 20, 0, 0, 0, 0, 0, 0, 0}; /* Dark Hole would take the 2700 with it */
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.selection[9] == 1);

    /* No trick is played in its place: neither with a card... */
    turn.tricks = 2;
    b = HAND(STRONG, BURN);
    foe(&b, 1, PARTNER_A);
    assert(played(&b, &o, &turn, &d) == STRONG && d.selection[8]);
    b.enemy_lp = 1000;
    assert(played(&b, &o, &turn, &d) == BURN && !d.selection[8]);
    /* ...nor with a monster: the fusion takes the last 1500, and the 1800 that
       would wait for the 900 does not. */
    b = HAND(PARTNER_A, PARTNER_B, STRONG);
    foe(&b, 1, PARTNER_A);
    turn.cards = 2;
    b.enemy_lp = 1600;
    assert(played(&b, &o, &turn, &d) == STRONG);
    b.enemy_lp = 1500;
    assert(played(&b, &o, &turn, &d) != STRONG && d.selection[1]);
    turn.cards = turn.tricks = 0;
    /* A wall is the stronger card, but not when the attack is all it takes. */
    b = HAND(PARTNER_A, WALL);
    own(&b, 0, TITAN);
    foe(&b, 1, STRONG);
    b.enemy_lp = 1900;
    assert(played(&b, &o, &turn, &d) == WALL);
    b.enemy_lp = 1800;
    assert(played(&b, &o, &turn, &d) == PARTNER_A);

    /* The field's side: nobody waits, nor baits, who can win now. */
    b = HAND(WEAK);
    foe(&b, 1, PARTNER_A);
    own(&b, 0, WEAK);
    hidden(&b, 3, STRONG);
    b.enemy_lp = 1500;
    assert(AiPlanner_Lure(&b, &o, &rules) == 3);
    b.enemy_lp = 1400;                                  /* 900, and the 500 behind it */
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    memset(&b.own[0], 0, sizeof b.own[0]);
    b.enemy_lp = 1000;
    b.back[2] = card(BURN);
    assert(AiPlanner_Lure(&b, &o, &rules) == -1);
    b.back[2].flags = HM_USED;
    assert(AiPlanner_Lure(&b, &o, &rules) == 3);

    /* A card that says whose life points: its own are a price, and no card is
       played that ends the duel for the other side, or heals it. */
    b = HAND(WEAK, PACT);
    assert(spell(&b, &o, &rules, card(PACT), &target, &first) == 4000 - 2000);
    assert(!spell(&b, &o, &rules, card(GIFT), &target, &first));
    b.enemy_lp = 1000;
    assert(spell(&b, &o, &rules, card(PACT), &target, &first) > WINNING && played(&b, &o, &turn, &d) == PACT);
    b.lp = 500;
    assert(!spell(&b, &o, &rules, card(PACT), &target, &first) && played(&b, &o, &turn, &d) == WEAK);
}

/* One of the eight the disc never turns, before what it cannot beat. */
static void check_retreat(void)
{
    HmDecision d;
    HmBoard b = HAND(WEAK);
    own(&b, 2, TITAN);
    b.own[2].effect = 1;
    assert(!AiPlanner_Retreat(&b).result);
    foe(&b, 0, TRIPLE);
    d = AiPlanner_Retreat(&b);
    assert(d.result == 2 && d.selection[9] == 3 && !d.selection[10] && d.selection[11] == 1);
    foe(&b, 1, WEAK);                                   /* it has something to attack */
    assert(!AiPlanner_Retreat(&b).result);
    b.pinned = 1;                                       /* and not while the Swords hold it */
    assert(AiPlanner_Retreat(&b).selection[9] == 3);
    b.own[2].effect = TITAN;                            /* the disc sees to the others */
    assert(!AiPlanner_Retreat(&b).result);
    b.own[2].effect = 1;
    b.own[2].flags = HM_DEFENSE;
    assert(!AiPlanner_Retreat(&b).result);
}

static HmRite brings(int result, unsigned field, int hand) { return (HmRite){result, field, hand}; }

/* A ritual is one more play of the turn: made when its monster is worth more
 * than the one that would come down, the cards and the monsters it takes. */
static void check_rituals(void)
{
    AiTurn turn = {4, 0, 0, 1, 1, 0, 0};
    HmOptions o = options();
    HmDecision d;
    HmBoard b = HAND(WEAK, RITE, STRONG, WEAK, EVEN);
    int i;
    can_do = brings(0, 0, 0);
    assert(played(&b, &o, &turn, &d) == EVEN);          /* not now */
    can_do = brings(TRIPLE, 0, 2);
    assert(played(&b, &o, &turn, &d) == RITE && d.selection[6] == 6 && d.selection[8] == 1 && !d.selection[1]);
    can_do = brings(TRIPLE, 0, 3);
    assert(played(&b, &o, &turn, &d) == RITE);
    o.materials = 3;                                    /* four cards are more than it can put together */
    assert(played(&b, &o, &turn, &d) == EVEN);
    o.materials = 4;
    turn.cards = 0;                                     /* it waits for no turn that fuses */
    assert(played(&b, &o, &turn, &d) == RITE);
    can_do = brings(STRONG, 0, 1);                      /* no better than what is in the hand */
    assert(played(&b, &o, &turn, &d) == EVEN);
    can_do = brings(TITAN, 0, 2);
    turn.cap = 2500;                                    /* nor more than this one may make */
    assert(played(&b, &o, &turn, &d) == EVEN);
    b.terrain = 6;                                      /* by its own 2700, not the 3200 it has there */
    assert(played(&b, &o, &turn, &d) == EVEN);
    turn.cap = 2700;
    assert(played(&b, &o, &turn, &d) == RITE);
    b.terrain = 0;
    turn.cap = 0;
    assert(played(&b, &o, &turn, &d) == RITE);
    o.spells = 0;                                       /* it does not know how */
    assert(played(&b, &o, &turn, &d) == EVEN);
    o.spells = 1;
    turn.slip = 1;                                      /* or has its mind elsewhere */
    assert(played(&b, &o, &turn, &d) == STRONG);
    turn.slip = 0;
    for (i = 0; i < 5; i++) b.back[i] = card(TRAP_1500); /* there is nowhere to set it */
    assert(played(&b, &o, &turn, &d) == EVEN);
    memset(b.back, 0, sizeof b.back);

    /* The fusion of the same turn: two cards for 2400, three for 3000. */
    b = HAND(RITE, PARTNER_A, PARTNER_B, WEAK, STRONG);
    turn.cards = 2;
    can_do = brings(TRIPLE, 0, 1);
    assert(played(&b, &o, &turn, &d) == RITE);
    can_do = brings(STURDY, 0, 1);
    assert(played(&b, &o, &turn, &d) != RITE && d.selection[1] && !d.selection[2]);
    turn.cards = 3;
    can_do = brings(TRIPLE, 0, 2);
    assert(played(&b, &o, &turn, &d) != RITE && d.selection[2]); /* the same monster for as many cards */
    can_do = brings(TITAN, 0, 2);
    assert(played(&b, &o, &turn, &d) != RITE);

    /* With what is on the field, even in a turn that fuses nothing: three weak
       ones for it, but not three that are as good, unless they are beaten. */
    turn.cards = 0;
    b = HAND(RITE, WEAK, STRONG);
    can_do = brings(TRIPLE, 1 | 2 | 8, 0);
    own(&b, 0, WEAK);
    own(&b, 1, PARTNER_A);
    own(&b, 3, WEAK);
    assert(played(&b, &o, &turn, &d) == RITE);
    own(&b, 0, TITAN);
    own(&b, 1, TITAN);
    own(&b, 3, TITAN);
    assert(played(&b, &o, &turn, &d) == STRONG);
    foe(&b, 2, TITAN);
    assert(played(&b, &o, &turn, &d) == STRONG);        /* they hold it */
    b.enemy[2].attack = 2900;
    b.enemy[2].defense = 2900;
    assert(played(&b, &o, &turn, &d) == RITE);          /* and here only it does */
    b.enemy[2].attack = b.enemy[2].defense = 3500;
    assert(played(&b, &o, &turn, &d) != RITE);          /* and here not even it */

    /* A hand without monsters. */
    b = HAND(RITE, SWORD);
    own(&b, 0, WEAK);
    own(&b, 1, PARTNER_A);
    own(&b, 3, WEAK);
    assert(played(&b, &o, &turn, &d) == RITE && d.selection[8] == 1);

    /* One that is not to be done hides nothing else of the hand, and is not
       done for want of a monster either: only put down when there is nothing
       but it. */
    can_do = brings(TRIPLE, 1 | 2 | 8, 0);
    turn.cap = 1800;
    b.hand[1] = card(CYLINDER);
    assert(played(&b, &o, &turn, &d) == CYLINDER);
    b.hand[1] = card(0);
    assert(played(&b, &o, &turn, &d) == RITE && d.selection[8] == 1);
    b = HAND(PARTNER_B, RITE, RAIGEKI);
    own(&b, 0, WEAK);
    own(&b, 1, PARTNER_A);
    own(&b, 3, WEAK);
    foe(&b, 1, STRONG);
    foe(&b, 2, STRONG);
    assert(played(&b, &o, &turn, &d) == RAIGEKI && !d.selection[8]);
    turn.cap = 0;
    assert(played(&b, &o, &turn, &d) == RITE);

    /* One still in the deck would take the place of a card of the hand. */
    b = HAND(WEAK, STRONG, WEAK, WEAK, WEAK, RITE);
    can_do = brings(TRIPLE, 0, 1);
    turn.cards = 4;
    assert(played(&b, &o, &turn, &d) == STRONG);

    /* The field phase of the same turn does it: before the attacks when they
       get better, after them when what it takes can attack first; and never
       when the duel is won without it. */
    b = HAND(WEAK, WEAK);
    b.back[2] = card(RITE);
    can_do = brings(TRIPLE, 0, 2);
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.result == 2 && d.selection[9] == 8 && d.selection[10] == 8);
    own(&b, 1, STRONG);
    foe(&b, 2, TITAN);
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.selection[9] == 8 && d.selection[10] == 8);
    can_do = brings(TRIPLE, 2, 0);
    foe(&b, 2, WEAK);
    b.enemy[2].flags = HM_DEFENSE;                      /* 1800 will do for it, and then comes the ritual */
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.selection[9] == 2 && d.selection[10] == 58);
    memset(&b.enemy[2], 0, sizeof b.enemy[2]);
    b.own[1].flags = HM_USED;
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.selection[9] == 8);
    b.own[1].flags = 0;
    b.enemy_lp = 1700;
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.selection[9] == 2 && d.selection[10] == 58);
    can_do = brings(0, 0, 0);
    b.enemy_lp = 8000;
    b.own[1].flags = HM_USED;
    d = AiPlanner_PlanField(&b, &o, &rules, 0);
    assert(d.result == 3);                              /* it waits */
}

/* --- any board at all ------------------------------------------------------ */

static unsigned random_state = 2026;
static int random_below(int n) { random_state = random_state * 1103515245u + 12345u; return (int)((random_state >> 16) % (unsigned)n); }

/* Whether the duel ends this turn once that play is made, as far as anyone
 * can tell. */
static int ends(const HmBoard *b, const HmOptions *o, const HmDecision *d)
{
    HandSearch s = {b, o, &rules, {{0}, 0, 0, 0}, 0, {0}};
    HmBoard next = *b;
    HmCard c = b->hand[d->selection[0] - 11];
    const int zone = d->selection[6] - 1;
    int i, target, first;
    if (c.type >= 20) return o->spells && !d->selection[8] && spell(b, o, &rules, c, &target, &first) > WINNING;
    c = d->selection[8] ? fielded(b, o, &rules, c) : combine(&s, b->own[zone], c); /* or on top of one in play */
    for (i = 1; i < 5 && d->selection[i]; i++) c = combine(&s, c, b->hand[d->selection[i] - 11]);
    if (d->selection[7]) c.star = c.star2;
    put(&next, zone, c);
    return attacks(&next, o).score >= HM_WIN;
}

/* Whether one card of the hand, whichever it is, ends it. */
static int could_end(const HmBoard *b, const HmOptions *o)
{
    int i, target, first;
    for (i = 0; i < b->hand_count; i++) {
        const Play one = {fielded(b, o, &rules, b->hand[i]), {i}, 1, -1, 0, 0};
        if (monster(b->hand[i]) ? free_zone(b) && wins(b, o, &one)
                                : o->spells && b->hand[i].type != 22 && spell(b, o, &rules, b->hand[i], &target, &first) > WINNING) return 1;
    }
    return 0;
}

static void check_any_board(void)
{
    static const int behind[] = {SWORD, RAIGEKI, TRAP_1500, TRAP_ANY, BURN, BLADE, HAMMER, CONTROLLER, CYLINDER, RITE};
    int round, fused = 0, plain = 0, rites = 0, ended = 0, from_the_back[CARDS] = {0};
    for (round = 0; round < 60000; round++) {
        const int window = random_below(4) ? 5 : 20;
        int hand[HM_HAND], i, j, best = -1, monsters = 0, full = 1, blocked;
        AiTurn turn = {random_below(2) ? 0 : 2 + random_below(4), random_below(3) ? 0 : 2500, 0, random_below(2), random_below(2),
                       random_below(2), random_below(3)};
        HmOptions o = options();
        HmDecision d;
        HmBoard b;
        for (i = 0; i < window; i++) hand[i] = 1 + random_below(CARDS - 1);
        b = board(hand, window);
        b.terrain = random_below(2);
        for (i = 0; i < 5; i++) {
            if (random_below(3)) b.enemy[i] = card(random_below(TRIPLE + 1));
            if (b.enemy[i].id && !random_below(3)) b.enemy[i].flags = HM_DEFENSE;
            if (b.enemy[i].id && !random_below(4)) { memset(&b.enemy[i], 0, sizeof b.enemy[i]); b.enemy[i].id = -1; b.enemy[i].flags = HM_DOWN; }
            if (random_below(2) && (j = random_below(TRIPLE + 1))) own(&b, i, j);
            if (!random_below(4)) b.back[i] = card(behind[random_below((int)(sizeof behind / sizeof *behind))]);
            full &= b.own[i].id != 0;
        }
        b.pinned = !random_below(8);
        b.enemy_pinned = !random_below(8);
        if (random_below(2)) b.enemy_lp = 100 * (1 + random_below(50));
        o.spells = random_below(2);
        o.guardian = random_below(2);
        can_do = brings(random_below(3) ? 0 : 1 + random_below(TRIPLE), 0, random_below(4));
        for (i = 0; can_do.result && i < 5; i++) if (b.own[i].id && !random_below(3)) can_do.field |= 1u << i;
        d = AiPlanner_PlanField(&b, &o, &rules, 0);
        assert(d.result == 3 || (d.result == 2 && d.selection[9] >= 1 && d.selection[9] <= 10));
        assert(d.result == 3 || (d.selection[9] > 5 ? b.back[d.selection[9] - 6].id : b.own[d.selection[9] - 1].id));
        if (d.result == 2 && d.selection[9] > 5) from_the_back[b.back[d.selection[9] - 6].id]++;
        d = AiPlanner_Hand(&b, &o, &rules, &turn);
        if (!d.result) continue;
        assert(d.result == 1);
        /* The game's own rules for the twelve bytes: hand cards once each,
           ending in a zero, onto one of the ten zones. */
        for (i = 0; i < 5 && d.selection[i]; i++) {
            assert(d.selection[i] >= 11 && d.selection[i] < 11 + window);
            for (j = 0; j < i; j++) assert(d.selection[j] != d.selection[i]);
        }
        for (j = i; j < 5; j++) assert(!d.selection[j]);
        assert(i >= 1 && d.selection[6] >= 1 && d.selection[6] <= 10 && d.selection[7] <= 1 && d.selection[8] <= 1);
        if (turn.cards < 2) assert(i == 1);
        else assert(i <= turn.cards);
        fused += i > 1;
        /* A ritual is set, never played from the hand, and only a real one. */
        if (b.hand[d.selection[0] - 11].type == 22) {
            assert(i == 1 && d.selection[6] > 5);
            if (d.selection[0] - 11 < 5 && can_do.result && o.spells) { assert(d.selection[8] == 1); rites++; }
        }
        /* On a turn that does not fuse, with room and no monster it sees and
           must hold against, what comes down is the strongest monster. */
        for (i = 0; i < window; i++) if (b.hand[i].type < 20) {
            HmCard c = b.hand[i];
            int bonus = terrain(c.type, b.terrain), attack = c.attack + bonus, defense = c.defense + bonus;
            int strong = (attack > 0 ? attack : 0) > defense - 1500 ? (attack > 0 ? attack : 0) : defense - 1500;
            monsters++;
            if (strong > best) best = strong;
        }
        for (blocked = 0, i = 0; i < 5; i++) blocked |= b.enemy[i].id > 0;
        /* Unless it wins now: a hand with a card that does never plays one
           that does not. */
        if (could_end(&b, &o)) {
            assert(ends(&b, &o, &d));
            ended++;
            continue;
        }
        if (turn.cards < 2 && monsters && !full && !blocked && b.hand[d.selection[0] - 11].type < 20) {
            HmCard c = b.hand[d.selection[0] - 11];
            int bonus = terrain(c.type, b.terrain), attack = c.attack + bonus, defense = c.defense + bonus;
            assert((attack > defense - 1500 ? attack : defense - 1500) == best || (attack <= 0 && defense - 1500 == best));
            plain++;
        }
    }
    assert(fused > 1000 && plain > 100 && rites > 100 && ended > 5000);
    assert(from_the_back[SWORD] > 100 && from_the_back[BLADE] > 100 && from_the_back[HAMMER] > 100);
    assert(from_the_back[CONTROLLER] > 100 && from_the_back[RITE] > 100 && !from_the_back[CYLINDER]);
}

int main(void)
{
    check_levels();
    check_tournament();
    check_special_levels();
    check_fair();
    check_rolls();
    check_strongest();
    check_fusions();
    check_full_field();
    check_defense();
    check_magic();
    check_tricks();
    check_cards_of_a_mod();
    check_wins();
    check_retreat();
    check_rituals();
    check_any_board();
    puts("ai levels: ok");
    return 0;
}
