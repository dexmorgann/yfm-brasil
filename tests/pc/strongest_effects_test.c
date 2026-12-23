/* The effects that take one monster, turn it to defense, or pay for the
 * attack a trap answers, from their JSON (monster_effects.c) to the field
 * (monster_effects_duel.c), on a stand-in duel:
 * - "which": "strongest" or "weakest" of a destroy or a defense, by the ATK
 *   each has on the field, face down or not, the first of equals
 * - "do": "defense" leaves those already in defense, and finds none left
 *   without a word
 * - "amount": "attacker" is the ATK of the monster attacking, and nothing
 *   outside a battle
 */
#ifdef NDEBUG
#undef NDEBUG
#endif
#include <assert.h>
#include <stdio.h>
#include <string.h>
#ifndef _WIN32
#include <sys/mman.h>
#endif

#include "game/display_object.h"
#include "game/duel_card.h"
#include "game/duel_effect_object_pool.h"
#include "game/duel_effect_tables.h"
#include "game/ai.h"
#include "game/display_object_system.h"
#include "game/display_object_work_slots.h"
#include "game/duel_grid.h"
#include "game/duel_scene.h"
#include "game/file_staging_buffer.h"
#include "pc/cards/attributes.h"
#include "pc/cards/cards.h"
#include "pc/cards/fields.h"
#include "pc/cards/monster_effects.h"
#include "pc/cards/monster_effects_duel.h"
#include "pc/mods/json.h"
#include "types.h"

#define PHASE_FIELD 5
#define PHASE_BATTLE 9
#define MAGIC 700   /* a mod's magic or trap, whose card_effects are the list under test */
#define TRAP 701

u16 gDuel_wSceneStateFlags;
DuelSideState gDuel_aSideStates[DUEL_SIDE_COUNT];
DuelSideState *gDuel_pActiveSideState = &gDuel_aSideStates[0];
DuelFieldGrid gDuel_abFieldGridCardRecordIndices;
u8 *gDuel_pActiveFieldGrid;
u8 gDuel_bActiveSide, gDuel_bSceneSubStep, gDuel_bSelectedTrapSlot, gDuel_bEffectState, gDuel_bQuitDialogState, gDuel_bTerrain;
u16 gDuel_wDisplayTransitionFlags, gDuel_wCardEffectFlags;
s8 gDuel_abBattleOutcome[2], gDuel_bBattleRemovalSlot0 = -1, gDuel_bBattleRemovalSlot1 = -1, gDuel_bPresentationCursor;
s16 gDuel_wSelectedTrapCardId;
u16 gDuel_awSavedRecordFlags[2], gDuel_awBattleDamage[2];
DuelEffectRequest *gDuelEffect_pTrackedRequest;
u8 D_800E9F64[256];
DisplayObjectWorkSlots gDisplayObject_apWorkSlots;
AiSelection gAi_Selection;
DuelCardRecord gDuel_aCardRecords[30];
u8 gDuelEffect_abGroupByEffectId[DUEL_EFFECT_ID_COUNT];
MonsterEffectsState gMonsterEffects;

static DisplayObject objects[30];
static DuelEffectRequest burst;
static int bursts, burst_id, turned[30], removal, removed_mask, notes, sounds;
static MonsterEffect read[MONSTER_EFFECTS_MAX];
static int read_count;

void Duel_ApplyCardObjectFlags(DisplayObject *object) { (void)object; }
void SD_SEPlayFull(u32 sound) { (void)sound; sounds++; }
void DuelEffect_StartRetailCardEffect(int card, int param) { if (!param) removal = card; }
void DuelCard_RemoveFromField(DuelCardRecord *card)
{
    removed_mask |= 1 << (card - gDuel_aCardRecords);
    card->status.f.flags = 0;
}
void DisplayObject_StartAlphaTransition(DisplayObject *object, u8 start, s16 target, s16 step)
{
    assert(start == 0 && target == DUEL_CARD_DISPLAY_DEFENSE_VALUE && step < 0);
    turned[object - objects]++;
}
DuelEffectRequest *DuelEffect_CreateRequest(s32 id)
{
    bursts++;
    burst_id = id;
    memset(&burst, 0, sizeof(burst));
    return &burst;
}
s32 Duel_CalcCardStats(DuelCardRecord *card)
{
    return (card->attack + card->stat_modifier) | (card->defense + card->stat_modifier) << 16;
}
s32 Duel_CalcBattleAttack(DuelCardRecord *card, DuelCardRecord *opponent) { (void)opponent; return Duel_CalcCardStats(card) & 0xFFFF; }
s32 Duel_CompareBattleStrength(DisplayObject *attacker, DisplayObject *defender) { (void)attacker; (void)defender; return 0; }
int Tables_StatCapEither(void) { return 9999; }
int Tables_StatCap(int defense) { (void)defense; return 9999; }

/* The cards: 1 to 99 Dragons, 100 up Warriors. */
int Cards_Valid(int card) { return card > 0 && card < 722; }
int Cards_Type(int card) { return card < 100 ? 0 : 3; }
int Cards_RetailType(int card) { return Cards_Type(card); }
int Cards_IsMonsterType(int type) { return type < 20; }
int Cards_TypeNamed(const char *name) { return !strcmp(name, "Dragon") ? 0 : !strcmp(name, "Warrior") ? 3 : -1; }
int Cards_Attribute(int card) { (void)card; return 0; }
int Cards_Level(int card) { (void)card; return 4; }
int Cards_Reference(const JsonValue *value) { (void)value; return 0; }
int Attributes_Value(const JsonValue *value) { (void)value; return -1; }
int Fields_Value(const JsonValue *value) { (void)value; return 0; }
int Fields_Declared(int field) { (void)field; return 0; }
int Fields_Carrier(int field) { return field; }
void Fields_Activate(int field) { (void)field; }
int Fields_Active(void) { return -1; }
int Cards_MonsterEffects(int card, const MonsterEffect **effects) { (void)card; *effects = NULL; return 0; }
int Cards_MonsterEffectsEx(int card, const MonsterEffectEx **effects) { (void)card; *effects = NULL; return 0; }
int Cards_CardEffects(int card, const MonsterEffect **effects)
{
    *effects = read;
    return card == MAGIC || card == TRAP ? read_count : 0;
}
int Cards_CardEffectsEx(int card, const MonsterEffectEx **effects) { (void)card; *effects = NULL; return 0; }
int Cards_CardEffectsReplace(int card) { return card == MAGIC; }
int Log_Wanted(int category) { (void)category; return 0; }
void Log_Printf(int category, const char *format, ...) { (void)category; (void)format; }
int Mods_DamageLife(int side, int life, int damage, int effect) { (void)side; (void)effect; return life - damage; }
void Mods_Dispatch(struct MemoriesModEvent *event) { (void)event; }
void Mods_Note(const char *mod, const char *format, ...) { (void)mod; (void)format; notes++; }

/* The list as a mod writes it; how many of its effects stand. */
static int effects(const char *text)
{
    char error[128];
    JsonDocument *document = Json_Parse(text, error, sizeof(error));
    assert(document);
    notes = 0;
    memset(read, 0, sizeof(read));
    read_count = CardEffects_Read("test", 0, Json_Root(document), read);
    Json_Free(document);
    return read_count;
}

static void put(int record, int card, int attack, int defense, int flags)
{
    DuelCardRecord *at = &gDuel_aCardRecords[record];
    at->card_id = card;
    at->attack = attack;
    at->defense = defense;
    at->stat_modifier = 0;
    at->status.f.flags = DUEL_CARD_FLAG_OCCUPIED | flags;
    at->object = &objects[record];
    objects[record].kind_index.card_record_index = record;
    objects[record].xy.s.x = 10 * record;
    objects[record].field_34.h.z = 1000 + record;
    gMonsterEffects.card[record] = (short)card;
    gMonsterEffects.face_up[record] = !(flags & DUEL_CARD_FLAG_FACE_DOWN);
}

/* The player's turn: one monster of theirs, four of the other side's. */
static void duel(void)
{
    memset(&gMonsterEffects, 0, sizeof(gMonsterEffects));
    memset(gDuel_aCardRecords, 0, sizeof(gDuel_aCardRecords));
    memset(turned, 0, sizeof(turned));
    bursts = burst_id = removal = removed_mask = sounds = 0;
    gDuel_wSceneStateFlags = PHASE_FIELD;
    gDuel_wCardEffectFlags = 0;
    gDuel_bActiveSide = 0;
    gDuel_wSelectedTrapCardId = 0;
    gDuel_aSideStates[0].life_points.unsigned_value = gDuel_aSideStates[1].life_points.unsigned_value = 8000;
    gMonsterEffects.ready = 1;
    gMonsterEffects.trap_battle_record[0] = gMonsterEffects.trap_battle_record[1] = -1;
    put(5, 100, 4000, 4000, 0);
    put(20, 101, 1800, 1000, 0);
    put(21, 1, 1200, 2000, 0);
    gDuel_aCardRecords[21].stat_modifier = 1000;                 /* 2200: an equip's */
    put(22, 102, 3000, 2500, DUEL_CARD_FLAG_DEFENSE_POSITION);
    put(23, 2, 2200, 100, DUEL_CARD_FLAG_FACE_DOWN);
}

static void play(int card, int side)
{
    MonsterEffects_CardPlayed(card, side);
    MonsterEffects_Update();
}

static void test_reading(void)
{
    assert(effects("[{\"do\":\"destroy\",\"which\":\"strongest\"},{\"do\":\"defense\",\"which\":\"Weakest\"},"
                   "{\"do\":\"defense\"},{\"do\":\"damage\",\"amount\":\"attacker\"},{\"do\":\"heal\",\"amount\":\"attacker\"}]") == 5);
    assert(!notes);
    assert(read[0].action == MONSTER_DO_DESTROY && read[0].which == MONSTER_WHICH_STRONGEST &&
           read[0].target == MONSTER_TARGET_OPPONENT);
    assert(read[1].action == MONSTER_DO_DEFENSE && read[1].which == MONSTER_WHICH_WEAKEST &&
           read[1].target == MONSTER_TARGET_OPPONENT);
    assert(read[2].which == MONSTER_WHICH_ALL);
    assert(read[3].amount == MONSTER_AMOUNT_ATTACKER && read[3].target == MONSTER_TARGET_OPPONENT);
    assert(read[4].amount == MONSTER_AMOUNT_ATTACKER && read[4].target == MONSTER_TARGET_OWN);
    /* What does not stand, each with its note. */
    assert(effects("[{\"do\":\"destroy\",\"which\":\"best\"}]") == 0 && notes == 1);
    assert(effects("[{\"do\":\"boost\",\"attack\":100,\"which\":\"strongest\"}]") == 0 && notes == 1);
    assert(effects("[{\"do\":\"damage\",\"amount\":\"defender\"}]") == 0 && notes == 1);
    /* A monster's own list: a flip takes the monster that attacked it, a summon the other side's, and none of them an
     * attacker's ATK. */
    {
        const char *text = "[{\"when\":\"flip\",\"do\":\"defense\"},{\"when\":\"summon\",\"do\":\"destroy\",\"which\":\"strongest\"},"
                           "{\"when\":\"summon\",\"do\":\"defense\",\"target\":\"own\"},"
                           "{\"when\":\"face_up\",\"do\":\"defense\"},{\"when\":\"summon\",\"do\":\"damage\",\"amount\":\"attacker\"}]";
        char error[128];
        JsonDocument *document = Json_Parse(text, error, sizeof(error));
        MonsterEffect own[MONSTER_EFFECTS_MAX];
        assert(document);
        notes = 0;
        assert(MonsterEffects_Read("test", 0, Json_Root(document), own) == 2 && notes == 3);
        assert(own[0].target == MONSTER_TARGET_BATTLE && own[1].target == MONSTER_TARGET_OPPONENT);
        Json_Free(document);
    }
    puts("reading: PASSED");
}

static void test_destroy(void)
{
    effects("[{\"do\":\"destroy\",\"which\":\"strongest\"}]");
    duel();
    play(MAGIC, 0);
    /* 3000 in defense is still the strongest; the player's own 4000 is not the opponent's. */
    assert(removal == 661 && gMonsterEffects.destroy_mask == 1u << 22);
    duel();
    gDuel_aCardRecords[22].status.f.flags = 0;
    play(MAGIC, 0);
    /* 1200 with an equip's 1000 against 2200 face down: equals, the first of them. */
    assert(gMonsterEffects.destroy_mask == 1u << 21);
    gDuel_aCardRecords[21].stat_modifier = 990;
    duel();
    gDuel_aCardRecords[22].status.f.flags = 0;
    gDuel_aCardRecords[21].stat_modifier = 990;
    play(MAGIC, 0);
    assert(gMonsterEffects.destroy_mask == 1u << 23);
    /* The other side's, played on its own turn against the player's one. */
    duel();
    gDuel_bActiveSide = 1;
    play(MAGIC, 1);
    assert(gMonsterEffects.destroy_mask == 1u << 5);
    effects("[{\"do\":\"destroy\",\"which\":\"weakest\"}]");
    duel();
    play(MAGIC, 0);
    assert(gMonsterEffects.destroy_mask == 1u << 20);
    effects("[{\"do\":\"destroy\",\"which\":\"strongest\",\"type\":\"Dragon\"}]");
    duel();
    play(MAGIC, 0);
    assert(gMonsterEffects.destroy_mask == 1u << 21);
    /* As before, without "which": all of them. */
    effects("[{\"do\":\"destroy\"}]");
    duel();
    play(MAGIC, 0);
    assert(gMonsterEffects.destroy_mask == (1u << 20 | 1u << 21 | 1u << 22 | 1u << 23));
    puts("destroy: PASSED");
}

static int in_defense(int record) { return !!(gDuel_aCardRecords[record].status.f.flags & DUEL_CARD_FLAG_DEFENSE_POSITION); }

static void test_defense(void)
{
    int record;
    effects("[{\"do\":\"defense\",\"which\":\"strongest\"}]");
    duel();
    play(MAGIC, 0);
    /* The strongest of those in attack: the one in defense has nowhere to turn to. */
    assert(in_defense(21) && turned[21] == 1 && !in_defense(20) && !in_defense(23) && !in_defense(5));
    assert(bursts == 1 && burst_id == 12 && burst.x == 210 && burst.z == 1021 && sounds == 1);
    assert(gMonsterEffects.pause > 0 && !removal);
    /* Face down stays face down. */
    duel();
    gDuel_aCardRecords[21].stat_modifier = 0;
    play(MAGIC, 0);
    assert(in_defense(23) && (gDuel_aCardRecords[23].status.f.flags & DUEL_CARD_FLAG_FACE_DOWN));
    effects("[{\"do\":\"defense\"}]");
    duel();
    play(MAGIC, 0);
    for (record = 20; record < 24; record++) assert(in_defense(record) && turned[record] == (record != 22));
    assert(!in_defense(5) && bursts == 1);
    /* Nobody left to turn: nothing to see, and the duel does not wait. */
    bursts = sounds = 0;
    gMonsterEffects.pause = 0;
    MonsterEffects_CardPlayed(MAGIC, 0);
    assert(!MonsterEffects_Update() && !bursts && !sounds);
    puts("defense: PASSED");
}

#ifndef _WIN32
/* The trap's two effects on an attack of record 21, 2200 with its equip's bonus, against the player's 5; how many
 * splashes were asked for. */
static int answer(void)
{
    int frames, shown = 0;
    duel();
    gDuel_aSideStates[0].max_life_points = gDuel_aSideStates[1].max_life_points = 8000;
    gDuel_aSideStates[0].life_points.unsigned_value = 5000;
    gDuel_bActiveSide = 1;
    gDuel_wSceneStateFlags = PHASE_BATTLE | DUEL_SCENE_FLAG_INITIALIZED;
    /* The battle lifts both off the field while it is shown. */
    MonsterEffects_TrackBattleParticipants(21, 5);
    gDuel_aCardRecords[21].status.f.flags = 0;
    gDuel_wSelectedTrapCardId = 690;
    MonsterEffects_TrapPresented(TRAP, 0);
    for (frames = 0; frames < 200; frames++) {
        MonsterEffects_Update();
        if (gMonsterEffects.splash_id) {
            assert(gMonsterEffects.splash_shown == 2200 || gMonsterEffects.splash_shown == -2200);
            shown++;
        }
    }
    assert(!gMonsterEffects.count && !gMonsterEffects.trap_pending);
    assert(gDuel_aSideStates[1].life_points.unsigned_value == 8000 - 2200);
    assert(gDuel_aSideStates[0].life_points.unsigned_value == 5000 + 2200);
    return shown;
}
#endif

static void test_attacker(void)
{
#ifndef _WIN32
    /* The splashes borrow the number of the retail effect bank's tables, at these addresses. */
    static const int heals[5] = {200, 500, 1000, 2000, 5000};
    static const short damages[5] = {50, 100, 200, 500, 1000};
    unsigned char *bank = mmap((void *)0x8015B000u, 0x1000, PROT_READ | PROT_WRITE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED, -1, 0);
    int i;
    if (bank == MAP_FAILED) {
        puts("attacker: SKIPPED (the bank's address is taken)");
        return;
    }
    effects("[{\"do\":\"damage\",\"amount\":\"attacker\"},{\"do\":\"heal\",\"amount\":\"attacker\"}]");
    /* Another bank than the retail one: no splash, the LP change alone. */
    assert(answer() == 0);
    for (i = 0; i < 5; i++) {
        memcpy(bank + 0x4BC + i * 0x24 + 0x1C, &heals[i], sizeof(heals[i]));
        memcpy(bank + 0x3D8 + i * 0x1E + 0x1C, &damages[i], sizeof(damages[i]));
    }
    assert(answer() == 2);
#endif
    /* With no attack to answer there is no ATK to pay. */
    duel();
    effects("[{\"do\":\"damage\",\"amount\":\"attacker\"}]");
    MonsterEffects_CardPlayed(MAGIC, 0);
    assert(!MonsterEffects_Update());
    assert(gDuel_aSideStates[1].life_points.unsigned_value == 8000 && gDuel_aSideStates[0].life_points.unsigned_value == 8000);
    puts("attacker: PASSED");
}

int main(void)
{
    test_reading();
    test_destroy();
    test_defense();
    test_attacker();
    puts("strongest effects: PASSED");
    return 0;
}
