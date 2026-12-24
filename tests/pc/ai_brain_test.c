/* Game > Difficulty in the game's own duel (src/pc/cards/ai_brain.c), against
 * the game's structures as a 32-bit build lays them out. The planner and the
 * levels are the real ones; their own test is ai_levels_test.c. */
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>
#include "../../src/pc/cards/ai_brain.c"

AiScriptState gAiScript_State;
AiActiveCard gDuel_aActiveCards[112];
s8 gDuel_bOpponentID;
s8 gDuel_bSide0ControllerSelector[2];
u8 gDuel_bActiveSide;
DuelSideState gDuel_aSideStates[2];
FileStagingBuffer gFile_StagingBuffer;
AiSelection gAi_Selection;
u8 gAiScript_abFieldScript[6144];
u8 gDuel_bTerrain;
s8 gDuel_aTerrainBoost[20][6];
s32 gDuel_adwCardStats[1024];
u16 gDuel_awPlayerDeck[4096];
uint32_t gRand_dwSeed = 1234;

static int difficulty, stands_for, secret_lookups;
static unsigned short record[2];
int Settings_Get(SettingId id) { assert(id == SET_DIFFICULTY); return difficulty; }
int Rivals_StandsFor(int duelist) { return duelist == 40 ? stands_for : duelist; }
int Duelists_BaseId(int duelist) { return duelist == 41 ? 17 : duelist; }
int Duelists_Valid(int duelist) { return duelist > 0 && duelist < 42; }
unsigned short *Duelists_RecordSlot(void *state, int duelist) { assert(state == gDuel_awPlayerDeck && duelist == gDuel_bOpponentID); return record; }
int Log_Wanted(LogChannel channel) { (void)channel; return 0; }
void Log_Printf(LogChannel channel, const char *format, ...) { (void)channel; (void)format; }
int Fields_Active(void) { return -1; }
long Tables_Value(int which, long retail) { (void)which; return retail; }
int Tables_TerrainBonus(int field, int type, int *bonus) { (void)field; (void)type; (void)bonus; return 0; }
int MonsterEffects_BattleImmunity(int a, int b) { (void)a; (void)b; return 0; }
int MonsterEffects_DestroysBoth(int record_index) { (void)record_index; return 0; }
int MonsterEffects_HasPiercingDamage(int a, int b) { (void)a; (void)b; return 0; }
int MonsterEffects_AiBattleEdge(int a, int b, int defense) { (void)a; (void)b; (void)defense; return 0; }
int Cards_Valid(int id) { return id > 0 && id < 1024; }
int Cards_EffectId(int id) { if (id == 999) secret_lookups++; return id; }
int Cards_AiId(int id) { return id; }
int Cards_MonsterEffects(int card, const MonsterEffect **effects) { (void)card; if (effects) *effects = 0; return 0; }
int Cards_MonsterEffectsEx(int card, const MonsterEffectEx **effects) { (void)card; if (effects) *effects = 0; return 0; }
s32 Duel_CalcGuardianStarMatchup(s32 a, s32 b) { (void)a; (void)b; return 0; }
/* 101 + 102 make 110. */
s32 Duel_CheckFusion(s32 a, s32 b) { return (a == 101 && b == 102) || (a == 102 && b == 101) ? 110 : 0; }
s32 Duel_CheckEquip(s32 a, s32 b) { (void)a; (void)b; return 0; }
/* Card 130 is a ritual, which can take place when `brings` says so. */
static int brings, takes;
s32 Duel_CheckRitual(DuelRitualResult *out, s32 id) { assert(!out); return id == 130 ? brings : 0; }
s32 Duel_RitualTaken(void) { return takes; }
/* Of a mod: 120 destroys the strongest alone, 121 is another Fake Trap, 122 an
 * Acid Trap Hole for up to 4000, 123 one that does something else instead. */
static const MonsterEffect alone_goes[] = {
    {.action = MONSTER_DO_DESTROY, .target = MONSTER_TARGET_OPPONENT, .type = -1, .attribute = -1, .which = MONSTER_WHICH_STRONGEST},
    {.action = MONSTER_DO_BOOST, .target = MONSTER_TARGET_OWN, .type = -2, .attribute = 3, .attack = 300, .each = MONSTER_EACH_ALL,
     .each_type = 5, .each_attribute = -1},
};
int Cards_CardEffects(int id, const MonsterEffect **effects) { *effects = id == 120 ? alone_goes : 0; return id == 120 ? 2 : 0; }
int Cards_CardEffectsEx(int id, const MonsterEffectEx **effects) { (void)id; *effects = 0; return 0; }
int Cards_CardEffectsReplace(int id) { return id == 120 || id == 123; }
int Cards_TrapId(int id) { return id == 121 ? 690 : id == 122 || id == 123 ? 685 : id >= 681 && id <= 690 ? id : 0; }
int Cards_TrapThreshold(int id, int fallback) { return id == 122 ? 4000 : fallback; }
int Tables_TrapThreshold(int trap, int retail) { return trap == 2 ? 1700 : retail; }
void Tables_EquipBoost(int equip, int monster, int *attack, int *defense) { *attack = equip + monster; *defense = 0; }

/* One chunk of a save state. */
struct MemoriesState { int loading, has; unsigned char bytes[256]; size_t size; };
int Memories_StateLoading(const MemoriesState *state) { return state->loading; }
int Memories_StateChunk(MemoriesState *state, const char *tag, const MemoriesStateField *fields, size_t count)
{
    assert(!strcmp(tag, "ai-brain") && count == 1 && fields->size <= sizeof(state->bytes));
    if (!state->loading) { memcpy(state->bytes, fields->data, fields->size); state->size = fields->size; state->has = 1; return 0; }
    if (!state->has || state->size != fields->size) return 0;
    memcpy(fields->data, state->bytes, fields->size);
    return 1;
}

static void stats(int id, int type, int attack, int defense)
{
    gDuel_adwCardStats[id - 1] = (attack / 10) | (defense / 10) << CARD_STAT_DEFENSE_SHIFT | type << CARD_STAT_TYPE_SHIFT |
        1 << CARD_STAT_GUARDIAN_STAR_1_SHIFT | 2 << CARD_STAT_GUARDIAN_STAR_2_SHIFT;
}
static void place(int slot, int id, int flags)
{
    AiActiveCard *c = &gDuel_aActiveCards[slot];
    const HmCard info = id ? card_info(id) : (HmCard){0};
    memset(c, 0, sizeof(*c));
    c->card_id = id;
    c->attack = info.attack;
    c->defense = info.defense;
    c->flags = flags;
    c->guardian_star = info.star;
}
/* A duel against `opponent` in its hand phase, with these five in hand. */
static void duel_begins(int level, int opponent_id)
{
    static const int hand[] = {100, 101, 103, 102, 100};
    int i;
    difficulty = level;
    gDuel_bOpponentID = opponent_id;
    gDuel_bActiveSide = 1;
    gDuel_bSide0ControllerSelector[0] = -1;
    gDuel_bSide0ControllerSelector[1] = 0;
    memset(gDuel_aActiveCards, 0, sizeof(gDuel_aActiveCards));
    memset(gDuel_aSideStates, 0, sizeof(gDuel_aSideStates));
    for (i = 0; i < 2; i++) {
        gDuel_aSideStates[i].life_points.unsigned_value = gDuel_aSideStates[i].max_life_points = 8000;
        memset(gDuel_aSideStates[i].hand, 1, 5);
        gDuel_aSideStates[i].deck_draw_cursor = 5;
    }
    for (i = 0; i < 5; i++) place(HAND + i, hand[i], 0);
    for (i = 5; i < 40; i++) place(HAND + i, i == 9 ? 104 : 100, 0); /* its deck's next cards */
    AiBrain_DuelStart();
}
static int asked(int field)
{
    int result = 0;
    memset(&gAi_Selection, 0, sizeof(gAi_Selection));
    gAiScript_State.script_base = field ? gAiScript_abFieldScript : gFile_StagingBuffer.bytes;
    gAiScript_State.script_cursor = gAiScript_State.script_base;
    return AiBrain_Run(&result) ? result : 0;
}

int main(void)
{
    MemoriesState state = {0}, empty = {1, 0, {0}, 0};
    int step, turn, fused, i;
    stats(100, 1, 500, 400);
    stats(101, 2, 900, 900);
    stats(102, 3, 800, 700);
    stats(103, 4, 1800, 1000);   /* the strongest of the hand */
    stats(104, 4, 2700, 2500);   /* the strongest of the next ten */
    stats(110, 5, 1950, 1800);   /* 101 + 102: worth it by 150 */
    stats(999, 5, 3000, 2500);
    stats(1, 1, 3000, 2500);     /* one of the eight the disc never turns to defense */
    stats(105, 4, 4500, 4000);

    /* Rex Raptor in the tournament plays the strongest of his five. */
    duel_begins(AI_LEVEL_TOURNAMENT, 9);
    assert(opponent()->skill < AI_SKILL_FIELD && AiBrain_Window(20) == 5 && !AiBrain_Luck());
    assert(AiBrain_LifePoints(0) == 8000 && AiBrain_LifePoints(1) == 8000 && AiBrain_Note(&step) == -1);
    for (turn = fused = 0; turn < 200; turn++) {
        gDuel_aSideStates[1].rank.turns_taken = (u8)turn;
        gDuel_aSideStates[0].rank.turns_taken = (u8)(turn / 3);
        assert(asked(0) == 1);
        if (gAi_Selection.bytes[1]) {
            assert(gAi_Selection.bytes[0] == 12 && gAi_Selection.bytes[1] == 14 && !gAi_Selection.bytes[2]);
            fused++;
        } else assert(gAi_Selection.bytes[0] == 13);
        assert(gAi_Selection.bytes[6] == 1 && gAi_Selection.bytes[8] == 1);
        assert(gRand_dwSeed == 1234); /* nothing of the game's own numbers is spent */
    }
    assert(fused >= 10 && fused <= 60); /* rarely, but he does */
    assert(!asked(1));                  /* his field phase is the disc's */
    /* A script the plan left the decision to is not interrupted. */
    gAiScript_State.script_base = gFile_StagingBuffer.bytes;
    gAiScript_State.script_cursor = gAiScript_State.script_base + 1;
    assert(!AiBrain_Run(&step));

    /* No level but the original leaves a 3000 in attack before a 4500 it cannot
       beat, be it one whose field the disc's script plays or not; before
       something it beats, it attacks. */
    for (i = 0; i < AI_LEVEL_COUNT; i++) for (turn = 1; turn < 40; turn++) {
        if (i == AI_LEVEL_ROULETTE || i == AI_LEVEL_ORIGINAL) continue;
        duel_begins(i, turn);
        place(OWN + 2, 1, 0);
        place(FOE + 1, 105, 0);
        assert(asked(1) == 2 && gAi_Selection.bytes[9] == 3 && !gAi_Selection.bytes[10] && gAi_Selection.bytes[11] == 1);
        place(OWN + 2, 1, HM_USED);
        assert(asked(1) != 2);
        place(OWN + 2, 1, 0);
        place(FOE + 1, 100, 0);
        assert(opponent()->skill < AI_SKILL_FIELD ? !asked(1) :
               asked(1) == 2 && gAi_Selection.bytes[10] == FOE + 1 && !gAi_Selection.bytes[11]);
    }
    duel_begins(AI_LEVEL_ORIGINAL, 17);
    place(OWN + 2, 1, 0);
    place(FOE + 1, 105, 0);
    assert(!asked(1));

    /* His rival stands a little below him. */
    stands_for = 9;
    duel_begins(AI_LEVEL_TOURNAMENT, 40);
    i = opponent()->skill;
    duel_begins(AI_LEVEL_TOURNAMENT, 9);
    assert(i < opponent()->skill);
    /* Another mod's duelist is as good as the one it copies: here, Kaiba. */
    duel_begins(AI_LEVEL_TOURNAMENT, 41);
    i = opponent()->skill;
    duel_begins(AI_LEVEL_TOURNAMENT, 17);
    assert(i == opponent()->skill && i >= AI_SKILL_FIELD);

    /* Kaiba plans his attacks: 1800 against a 900 in attack. */
    place(OWN, 103, 0);
    place(FOE, 101, 0);
    assert(asked(1) == 2 && gAi_Selection.bytes[9] == 1 && gAi_Selection.bytes[10] == FOE && !gAi_Selection.bytes[11]);
    place(OWN, 103, HM_USED);
    assert(asked(1) == 3); /* nothing left to do */

    /* A face-down card is only a face-down card, unless the level says so. */
    duel_begins(AI_LEVEL_TOURNAMENT, 17);
    place(FOE + 1, 999, HM_DOWN);
    secret_lookups = 0;
    assert(asked(0) == 1 && !secret_lookups);
    duel_begins(AI_LEVEL_EYE, 17);
    place(FOE + 1, 999, HM_DOWN);
    secret_lookups = 0;
    assert(asked(0) == 1 && secret_lookups);

    /* The heart of the cards: the 2700 that is still in the deck. */
    duel_begins(AI_LEVEL_HEART, 17);
    assert(AiBrain_Window(5) == 12 && asked(0) == 1);
    assert(gAi_Selection.bytes[0] == HAND + 9 || gAi_Selection.bytes[1]);
    gDuel_aSideStates[1].deck_draw_cursor = 38;     /* two cards left */
    assert(AiBrain_Window(5) == 7);
    gDuel_aSideStates[1].hand[4] = -1;              /* none, and a hand that is not full */
    gDuel_aSideStates[1].deck_draw_cursor = 40;
    assert(AiBrain_Window(5) == 4);

    /* My Difficulty: his five cards, never the deck's next ones nor a card
       face down, even for Pegasus; and the fusion they make in every turn,
       however late in the duel, when it is needed. */
    duel_begins(AI_LEVEL_FAIR, 38);
    assert(opponent()->skill == 95 && opponent()->fuse == 100 && opponent()->tricks == 30);
    place(FOE + 1, 999, HM_DOWN);
    secret_lookups = 0;
    assert(AiBrain_Window(20) == 5);
    for (turn = 0; turn < 40; turn++) {
        gDuel_aSideStates[1].rank.turns_taken = gDuel_aSideStates[0].rank.turns_taken = (u8)turn;
        gDuel_aSideStates[1].deck_draw_cursor = 5 + turn / 2;
        assert(asked(0) == 1 && gAi_Selection.bytes[0] == 12 && gAi_Selection.bytes[1] == 14 && !gAi_Selection.bytes[2]);
    }
    assert(!secret_lookups);
    gDuel_aSideStates[1].deck_draw_cursor = 33;      /* seven cards left: only for a monster nothing else beats */
    assert(asked(0) == 1 && gAi_Selection.bytes[0] == 13 && !gAi_Selection.bytes[1]);
    place(FOE, 104, 0);
    assert(asked(0) == 1 && gAi_Selection.bytes[0] == 12 && gAi_Selection.bytes[1] == 14);
    gDuel_aSideStates[1].deck_draw_cursor = 39;      /* the next draw needs two */
    assert(asked(0) == 1 && !gAi_Selection.bytes[1]);
    place(HAND + 3, 100, 0);                         /* a hand without the pair makes none */
    gDuel_aSideStates[1].deck_draw_cursor = 9;
    assert(asked(0) == 1 && !gAi_Selection.bytes[1]);

    /* And his tricks: some of the turns, the 1950 that would beat a 1800 waits
       for it, hidden, and the next turn or a later one it attacks. */
    stats(106, 6, 1950, 1000);
    fused = 0;
    for (turn = 0; turn < 200; turn++) {
        duel_begins(AI_LEVEL_FAIR, 38);
        for (i = 0; i < 5; i++) place(HAND + i, i == 2 ? 106 : 100, 0);
        gDuel_aSideStates[1].rank.turns_taken = (u8)turn;
        place(FOE, 103, 0);
        assert(asked(0) == 1 && gAi_Selection.bytes[0] == 13 && gAi_Selection.bytes[8] == 1);
        place(OWN, 106, HM_DOWN);
        if (asked(1) == 3) fused++;
        else assert(gAi_Selection.bytes[9] == 1 && gAi_Selection.bytes[10] == FOE);
    }
    assert(fused >= 35 && fused <= 80);
    duel_begins(AI_LEVEL_NIGHTMARE, 38);
    for (turn = 0; turn < 200; turn++) {
        gDuel_aSideStates[1].rank.turns_taken = (u8)turn;
        place(FOE, 103, 0);
        place(OWN, 106, HM_DOWN);
        assert(asked(1) == 2 && gAi_Selection.bytes[10] == FOE);
    }

    /* What the cards do is what the game says they do. */
    {
        HmEffect does[HM_FX_MAX];
        HmRite one = {0};
        int attack = 1, defense = 1, itself = 0;
        assert(rules.stops(121) == 9999 && rules.stops(122) == 4000 && !rules.stops(123) && !rules.stops(100));
        assert(rules.stops(681) == 500 && rules.stops(683) == 1700 && rules.stops(685) == 3000 && rules.stops(686) >= 9999);
        assert(!rules.stops(687) && rules.stops(690) == 9999);
        assert(rules.played(120, does, &itself) == 2 && itself && does[0].which == HM_WHICH_STRONGEST && !does[0].of);
        assert(does[0].action == HM_DO_DESTROY && does[0].target == HM_TARGET_OPPONENT && !does[0].conds && !does[0].each_of);
        assert(does[1].of == 255 && does[1].each_of == 6 && does[1].conds == 1);
        assert(!rules.played(337, does, &itself) && !itself);
        rules.boost(300, 7, &attack, &defense);
        assert(attack == 307 && !defense);
        assert(!rules.rite(130, &one));
        brings = 104;
        takes = 0x204;
        assert(rules.rite(130, &one) && one.result == 104 && one.field == 4 && one.hand == 2);
    }

    /* A ritual: set in the hand phase, and done in the field phase of the same
       turn, when it brings more than the hand has. */
    stats(130, 22, 0, 0);
    duel_begins(AI_LEVEL_FAIR, 38);
    place(HAND + 4, 130, 0);
    takes = 0x200;
    assert(asked(0) == 1 && gAi_Selection.bytes[0] == HAND + 4 && !gAi_Selection.bytes[1]);
    assert(gAi_Selection.bytes[6] == OWN_BACK && gAi_Selection.bytes[8] == 1);
    place(HAND + 4, 0, 0);
    place(OWN_BACK, 130, HM_DOWN);
    gDuel_aSideStates[1].hand[4] = -1;
    assert(asked(1) == 2 && gAi_Selection.bytes[9] == OWN_BACK && gAi_Selection.bytes[10] == OWN_BACK);
    /* What it takes from the hand comes out of the deck: one card with fewer
       than twenty left, none with fewer than ten. */
    {
        HmRite one = {0};
        const u8 drawn = gDuel_aSideStates[1].deck_draw_cursor;
        gDuel_aSideStates[1].deck_draw_cursor = 20;
        assert(rules.rite(130, &one) && one.hand == 2);
        gDuel_aSideStates[1].deck_draw_cursor = 21;
        assert(!rules.rite(130, &one));
        takes = 0x101;
        assert(rules.rite(130, &one) && one.hand == 1 && one.field == 1);
        gDuel_aSideStates[1].deck_draw_cursor = 31;
        assert(!rules.rite(130, &one));
        takes = 7;
        assert(rules.rite(130, &one) && one.field == 7 && !one.hand);
        gDuel_aSideStates[1].deck_draw_cursor = drawn;
        /* Nor more ATK than the fusions of this opponent may have, which My
           Difficulty does not limit; in both phases, the two ask here. */
        duel_begins(AI_LEVEL_TOURNAMENT, 1);
        assert(opponent()->cap && card_info(104).attack > opponent()->cap && !rules.rite(130, &one) && !one.result);
        duel_begins(AI_LEVEL_FAIR, 1);
        assert(rules.rite(130, &one) && one.result == 104);
        duel_begins(AI_LEVEL_FAIR, 38);
        place(OWN_BACK, 130, HM_DOWN);
    }
    brings = 0;
    assert(asked(1) == 3);
    duel_begins(AI_LEVEL_FAIR, 38);
    place(HAND + 4, 130, 0);
    assert(asked(0) == 1 && gAi_Selection.bytes[0] == 12 && gAi_Selection.bytes[1] == 14);

    /* Original: not a byte is touched. */
    duel_begins(AI_LEVEL_ORIGINAL, 17);
    assert(!asked(0) && !asked(1) && AiBrain_Window(16) == 16 && !gAi_Selection.bytes[0]);
    /* Nor in a duel between two players, nor on the player's own turn. */
    duel_begins(AI_LEVEL_NIGHTMARE, 17);
    assert(asked(0) && AiBrain_Luck() == 100);
    gDuel_bActiveSide = 0;
    assert(!asked(0));
    gDuel_bActiveSide = 1;
    gDuel_bOpponentID = -1;
    assert(!asked(0) && !AiBrain_Luck() && AiBrain_Window(5) == 5);

    /* 4000 each. */
    duel_begins(AI_LEVEL_ANIME, 9);
    assert(AiBrain_LifePoints(0) == 4000 && AiBrain_LifePoints(1) == 4000);

    /* The ladder follows the record; the roulette tells what it drew. */
    record[0] = 7;
    duel_begins(AI_LEVEL_LADDER, 9);
    assert(AiBrain_Note(&step) == AI_LEVEL_LADDER && step == 82 && opponent()->skill == 82);
    gRand_dwSeed = 99;
    duel_begins(AI_LEVEL_ROULETTE, 9);
    i = AiBrain_Note(&step);
    assert(i >= 0 && i != AI_LEVEL_ROULETTE && step == -1);

    /* A state brings its duel back whatever the menu and the seed say now;
     * one from before this module takes the menu's when it is next asked. */
    AiBrain_State(&state);
    gRand_dwSeed = 5;
    duel_begins(AI_LEVEL_ANIME, 9);
    state.loading = 1;
    AiBrain_State(&state);
    assert(AiBrain_Note(&step) == i);
    difficulty = AI_LEVEL_CHAIN;
    assert(opponent()->level == i);                  /* a change in the menu waits for the next duel */
    AiBrain_State(&empty);
    assert(AiBrain_Note(&step) == -1 && opponent()->level == AI_LEVEL_CHAIN);
    puts("ai brain: ok");
    return 0;
}
