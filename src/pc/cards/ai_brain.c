/* The opponents of Game > Difficulty in the game's own duel (ai_brain.h). */
#include "ai_brain.h"
#include "ai_levels.h"
#include "ai_planner.h"
#include "cards.h"
#include "fields.h"
#include "monster_effects_duel.h"
#include "tables.h"
#include "pc/debug/log.h"
#include "pc/free_duel/duelists.h"
#include "pc/free_duel/rivals.h"
#include "pc/guest/state.h"
#include "pc/platform/settings.h"
#include "pc/rng.h"
#define AI_GET_HAND_SIZE_RETURNS_S32 /* as narrow_returns.c defines it */
#include "game/ai.h"
#include "game/ai_script.h"
#include "game/duel_card.h"
#include "game/duel_scene.h"
#define D_8009B360_AS_SIDE_ARRAY
#define DUEL_TERRAIN_SCALAR_IN_DATA
#include "game/duel_effect_object_pool.h"
#include "game/duel_card_stat_rules.h"
#define DUEL_PACKAGE_STAGE_RAW_ARENAS
#include "game/display_object_system.h"
#include "game/mem_card.h"
#include <string.h>

/* A rival stands a little below the opponent of the disc whose round it comes
 * before (rivals.h). */
#define RIVAL_STEP 3
/* gDuel_aActiveCards, as the side to play sees it (src/game/ai_constants.h). */
enum { OWN = 1, OWN_BACK = 6, HAND = 11, FOE = 56, FOE_BACK = 61 };

/* The duel in progress. It is in every save state: the roulette's draw and
 * the ladder's step must come back with the duel, not be taken again. */
static struct {
    int known;
    int setting;       /* the level chosen in the menu, the roulette itself included */
    unsigned seed;
    AiProfile profile;
} duel;

static void resolve(void)
{
    int opponent = gDuel_bOpponentID, round = Rivals_StandsFor(opponent), stage;
    unsigned short *record = Duelists_RecordSlot(gDuel_awPlayerDeck, opponent);
    stage = round != opponent ? AiLevels_Stage(round) - RIVAL_STEP : AiLevels_Stage(Duelists_BaseId(opponent));
    duel.setting = Settings_Get(SET_DIFFICULTY);
    duel.seed = gRand_dwSeed; /* read, never drawn: the game's own numbers go on as without this module */
    AiLevels_Profile(&duel.profile, duel.setting, stage, AiLevels_Peeks(opponent), record[0], record[1], duel.seed);
    duel.known = 1;
    LOG(LOG_DUEL_EFFECTS, "difficulty: \"%s\" against duelist %d (stage %d, record %d-%d): skill %d, fuses %d%% up to %d, "
        "%d cards, sees %d, luck %d%%, life points %d-%d", AiLevels_Name(duel.profile.level), opponent, stage, record[0],
        record[1], duel.profile.skill, duel.profile.fuse, duel.profile.cap, duel.profile.window, duel.profile.sees,
        duel.profile.luck, duel.profile.life[0], duel.profile.life[1]);
}

/* This duel's opponent; a state saved before this module had one takes it
 * from the setting the first time it is asked for. */
static const AiProfile *opponent(void)
{
    if (!duel.known) resolve();
    return &duel.profile;
}

void AiBrain_DuelStart(void) { resolve(); }
int AiBrain_LifePoints(int side) { return opponent()->life[side != 0]; }
int AiBrain_Luck(void) { return gDuel_bOpponentID > 0 ? opponent()->luck : 0; }

int AiBrain_Note(int *step)
{
    *step = -1;
    if (!duel.known || gDuel_bOpponentID <= 0) return -1;
    if (duel.setting == AI_LEVEL_LADDER) *step = duel.profile.skill;
    return duel.setting == AI_LEVEL_LADDER || duel.setting == AI_LEVEL_ROULETTE ? duel.profile.level : -1;
}

/* Whether the side to play is the computer's, against a player. */
static int plays(void)
{
    return gDuel_bActiveSide < 2 && gDuel_bSide0ControllerSelector[gDuel_bActiveSide] >= 0 && gDuel_bOpponentID > 0 &&
           Duelists_Valid(gDuel_bOpponentID);
}

static int deck_left(int side)
{
    int left = DECK_SIZE - gDuel_aSideStates[side].deck_draw_cursor;
    return left < 0 ? 0 : left > DECK_SIZE ? DECK_SIZE : left;
}

int AiBrain_Window(int disc)
{
    int i, side = gDuel_bActiveSide, held = 0, count;
    if (!plays() || opponent()->level == AI_LEVEL_ORIGINAL) return disc;
    for (i = 0; i < HAND_SIZE; i++) held += gDuel_aSideStates[side].hand[i] >= 0;
    /* The snapshot's deck cards start at the sixth place of the hand
       (Duel_ApplyAiHandSelection): there are none beside a hand that is not
       full, which is one the deck has run out for. */
    count = held < HAND_SIZE ? held : held + deck_left(side);
    if (count > opponent()->window) count = opponent()->window;
    return count > HM_HAND ? HM_HAND : count;
}

/* --- what the planner asks of the cards ----------------------------------- */

static int doom(int action)
{
    return action == MONSTER_DO_DESTROY_BOTH ? HM_DOOM : action ? HM_DOOM_SPARE : 0;
}

static HmCard card_info(int id)
{
    HmCard c = {0};
    unsigned stats;
    if (!Cards_Valid(id)) return c;
    stats = (unsigned)gDuel_adwCardStats[id - 1];
    c.id = id;
    c.effect = Cards_EffectId(id);
    c.type = (stats >> CARD_STAT_TYPE_SHIFT) & CARD_STAT_TYPE_MASK;
    /* A mod's magic or trap card does what its data says: it is weighed as a
       card of the disc only when the mod says which ("ai_effect"). */
    if (c.type == CARD_TYPE_MAGIC || c.type == CARD_TYPE_TRAP) {
        int like = Cards_AiId(id);
        c.effect = like > 0 ? like : 0;
    }
    c.attack = (stats & CARD_STAT_VALUE_MASK) * CARD_STAT_SCALE;
    c.defense = ((stats >> CARD_STAT_DEFENSE_SHIFT) & CARD_STAT_VALUE_MASK) * CARD_STAT_SCALE;
    c.star = (stats >> CARD_STAT_GUARDIAN_STAR_1_SHIFT) & 15;
    c.star2 = (stats >> CARD_STAT_GUARDIAN_STAR_2_SHIFT) & 15;
    if (c.type < CARD_TYPE_MAGIC) {
        if (MonsterEffects_BattleImmunity(-1, -id) < 0) c.flags |= HM_IMMUNE;
        if (MonsterEffects_HasPiercingDamage(-id, -1)) c.flags |= HM_PIERCE;
        c.flags |= doom(MonsterEffects_DestroysBoth(-id));
    }
    return c;
}

static int terrain_bonus(int type, int field)
{
    int bonus;
    if (type < 0 || type >= CARD_TYPE_MAGIC) return 0;
    if (Tables_TerrainBonus(field, type, &bonus)) return bonus;
    return field >= 1 && field <= 6 ? gDuel_aTerrainBoost[type][field - 1] * CARD_STAT_SCALE : 0;
}

/* Calls of our own rather than the game's functions themselves: in the 64-bit
 * builds the address of one is not a native function's. */
static int fusion(int a, int b) { return Duel_CheckFusion(a, b); }
static int equip(int card, int monster) { return Duel_CheckEquip(card, monster); }
static int ritual(int card) { return Duel_CheckRitual(0, card); }
static int star_matchup(int attacker, int defender) { return Duel_CalcGuardianStarMatchup(attacker, defender); }

static short within_short(int value) { return (short)(value > 0x7FFF ? 0x7FFF : value < -0x8000 ? -0x8000 : value); }
/* A type filter as the planner has it: plus one, 0 for any. */
static unsigned char only(signed char type) { return type == -1 ? 0 : (unsigned char)((unsigned char)type + 1); }

/* A card's effects as the planner weighs them, as many as it has room for.
 * The board knows no attribute: an effect for one of them only is no more
 * certain than one with a condition. */
static int weighed(const MonsterEffect *effects, const MonsterEffectEx *more, int n, HmEffect *out)
{
    int e;
    if (!effects) return 0;
    if (n > HM_FX_MAX) n = HM_FX_MAX;
    for (e = 0; e < n; e++) {
        const MonsterEffect *from = &effects[e];
        HmEffect *h = &out[e];
        h->when = from->when;
        h->action = from->action;
        h->target = from->target;
        h->attack = from->attack;
        h->defense = from->defense;
        h->amount = within_short(from->amount);
        h->each = from->each;
        h->card = within_short(from->card);
        h->conds = (unsigned char)((more ? more[e].cond_count : 0) + (from->attribute >= 0) +
                                   (from->each && from->each_attribute >= 0));
        h->which = (unsigned char)(from->action == MONSTER_DO_DESTROY || from->action == MONSTER_DO_DEFENSE ? from->which : 0);
        h->of = only(from->type);
        h->each_of = from->each ? only(from->each_type) : 0;
    }
    return n;
}

static int effects_of(int id, HmEffect *out)
{
    const MonsterEffect *effects = NULL;
    const MonsterEffectEx *more = NULL;
    int n;
    if (id <= 0) return 0;
    n = Cards_MonsterEffects(id, &effects);
    Cards_MonsterEffectsEx(id, &more);
    return weighed(effects, more, n, out);
}

/* What a magic card of a mod does by its own data ("card_effects"). */
static int played(int id, HmEffect *out, int *alone)
{
    const MonsterEffect *effects = NULL;
    const MonsterEffectEx *more = NULL;
    const int n = Cards_CardEffects(id, &effects);
    Cards_CardEffectsEx(id, &more);
    *alone = Cards_CardEffectsReplace(id);
    return weighed(effects, more, n, out);
}

/* The most ATK a set trap stops: the mods' limits over the disc's, and any
 * for the one that stops the attack itself and harms nobody (Fake Trap). */
static int stops(int id)
{
    static const int retail[DUEL_ATTACK_TRAP_COUNT] = {
        DUEL_HOUSE_OF_ADHESIVE_TAPE_ATTACK_THRESHOLD, DUEL_EATGABOON_ATTACK_THRESHOLD, DUEL_BEAR_TRAP_ATTACK_THRESHOLD,
        DUEL_INVISIBLE_WIRE_ATTACK_THRESHOLD, DUEL_ACID_TRAP_HOLE_ATTACK_THRESHOLD, DUEL_WIDESPREAD_RUIN_ATTACK_THRESHOLD};
    const int trap = Cards_TrapId(id), at = trap - DUEL_ATTACK_TRAP_FIRST_CARD_ID;
    /* One whose data takes the place of the disc's effect springs, but the
       attack goes on. */
    if (Cards_CardEffectsReplace(id)) return 0;
    if (trap == DUEL_FAKE_TRAP_CARD_ID) return 9999;
    return at >= 0 && at < DUEL_ATTACK_TRAP_COUNT ? Cards_TrapThreshold(id, Tables_TrapThreshold(at, retail[at])) : 0;
}

static void boost(int card, int monster, int *attack, int *defense) { Tables_EquipBoost(card, monster, attack, defense); }

/* The ritual a card can do now. Every card it takes from the hand is one the
 * deck runs out sooner by, as with a fusion (this_turn); and the most ATK this
 * opponent's fusions may have is its rituals' too, in both phases. */
static int rite(int card, HmRite *out)
{
    const int taken = (out->result = Duel_CheckRitual(0, card)) ? Duel_RitualTaken() : 0;
    const int left = deck_left(gDuel_bActiveSide), cap = opponent()->cap;
    out->field = (unsigned)taken & 0xFF;
    out->hand = taken >> 8;
    if (out->hand > (left < 10 ? 0 : left < 20 ? 1 : HAND_SIZE)) out->result = 0;
    if (cap && out->result && card_info(out->result).attack > cap) out->result = 0;
    return out->result != 0;
}

static const HmRules rules = {card_info, fusion, equip, terrain_bonus, ritual, effects_of, boost, played, stops, rite};

/* --- the board ------------------------------------------------------------ */

/* The card at a place of the snapshot. One the opponent may not know is only
 * its position: nothing about it is looked up. */
static HmCard seen(int place, int secret)
{
    const AiActiveCard at = gDuel_aActiveCards[place];
    const int state = at.flags & (HM_USED | HM_DOWN | HM_DEFENSE);
    HmCard c = {0};
    if (!at.card_id) return c;
    if (secret && (at.flags & HM_DOWN)) {
        c.id = -1;
        c.type = place >= FOE_BACK ? CARD_TYPE_TRAP : 0;
        c.flags = state;
        return c;
    }
    c = card_info(at.card_id);
    c.flags |= state;
    c.attack = at.attack;
    c.defense = at.defense;
    c.star = at.guardian_star;
    return c;
}

/* When the count of a monster's "battle_immunity" starts over (HM_RESET_*). */
static unsigned char shield_reset(int card)
{
    const MonsterEffect *effects = NULL;
    const MonsterEffectEx *more = NULL;
    int n, e;
    n = Cards_MonsterEffects(card, &effects);
    Cards_MonsterEffectsEx(card, &more);
    for (e = 0; effects && more && e < n; e++) {
        if (effects[e].when == MONSTER_WHEN_FACE_UP && effects[e].action == MONSTER_DO_BATTLE_IMMUNITY &&
            more[e].battle_modifier != MONSTER_BATTLE_MOD_ALWAYS &&
            more[e].battle_modifier <= MONSTER_BATTLE_MOD_AFTER_3_ATTACKS)
            return more[e].battle_reset;
    }
    return HM_RESET_TURN;
}

/* What a mod's monster effects make of the battles between the two rows. */
static void read_battles(HmBoard *b, int side)
{
    int i, j, d;
    for (i = 0; i < 5; i++) {
        const int own = side * 15 + 5 + i, foe = (side ^ 1) * 15 + 5 + i;
        int immunity;
        if (b->own[i].id > 0) {
            if (!(b->own[i].flags & HM_DOWN)) b->own_fx_count[i] = (unsigned char)effects_of(b->own[i].id, b->own_fx[i]);
            immunity = MonsterEffects_BattleImmunity(-1, own);
            if (immunity < 0) b->own[i].flags |= HM_IMMUNE;
            else if (immunity > 0) {
                b->own_shields[i] = (unsigned char)immunity;
                b->own_shield_reset[i] = shield_reset(b->own[i].id);
            }
            if (MonsterEffects_HasPiercingDamage(own, -1)) b->own[i].flags |= HM_PIERCE;
            b->own[i].flags |= doom(MonsterEffects_DestroysBoth(own));
        }
        if (b->enemy[i].id > 0) {
            if (!(b->enemy[i].flags & HM_DOWN))
                b->enemy_fx_count[i] = (unsigned char)effects_of(b->enemy[i].id, b->enemy_fx[i]);
            immunity = MonsterEffects_BattleImmunity(-1, foe);
            if (immunity < 0) b->enemy[i].flags |= HM_IMMUNE;
            else if (immunity > 0) {
                b->enemy_shields[i] = (unsigned char)immunity;
                b->enemy_shield_reset[i] = shield_reset(b->enemy[i].id);
            }
            if (MonsterEffects_HasPiercingDamage(foe, -1)) b->enemy[i].flags |= HM_PIERCE;
            b->enemy[i].flags |= doom(MonsterEffects_DestroysBoth(foe));
        }
    }
    for (i = 0; i < 5; i++) for (j = 0; j < 5; j++) {
        const int own = side * 15 + 5 + i, foe = (side ^ 1) * 15 + 5 + j;
        if (b->own[i].id <= 0 || b->enemy[j].id <= 0) continue;
        if (MonsterEffects_BattleImmunity(own, foe) < 0) b->enemy_immune[j] |= (unsigned char)(1u << i);
        if (MonsterEffects_HasPiercingDamage(own, foe)) b->own_pierce[i] |= (unsigned char)(1u << j);
        if (MonsterEffects_BattleImmunity(foe, own) < 0) b->own_immune[i] |= (unsigned char)(1u << j);
        if (MonsterEffects_HasPiercingDamage(foe, own)) b->enemy_pierce[j] |= (unsigned char)(1u << i);
        for (d = 0; d < 2; d++) {
            b->edge[i][j][d] = MonsterEffects_AiBattleEdge(OWN + i, FOE + j, d);
            b->hit[j][i][d] = MonsterEffects_AiBattleEdge(FOE + j, OWN + i, d);
        }
    }
}

static void read_board(HmBoard *b, int sees)
{
    const int side = gDuel_bActiveSide;
    int i;
    memset(b, 0, sizeof(*b));
    /* A mod's field borrows one of the disc's for its picture; the bonuses
       are its own. */
    b->terrain = Fields_Active() >= 0 ? Fields_Active() : gDuel_bTerrain;
    b->spellbinding = (int)Tables_Value(TABLES_VALUE_SPELLBINDING, 500);
    b->shadow_spell = (int)Tables_Value(TABLES_VALUE_SHADOW_SPELL, 1000);
    b->lp = gDuel_aSideStates[side].life_points.unsigned_value;
    b->max_lp = gDuel_aSideStates[side].max_life_points;
    b->enemy_lp = gDuel_aSideStates[side ^ 1].life_points.unsigned_value;
    b->pinned = gDuel_aSideStates[side].swords_turns_remaining != 0;
    /* The player's count drops as the player's turn starts: at 1 it attacks
       again on that turn. */
    b->enemy_pinned = gDuel_aSideStates[side ^ 1].swords_turns_remaining > 1;
    for (i = 0; i < 5; i++) {
        b->own[i] = seen(OWN + i, 0);
        if (b->own[i].id) b->own[i].zone = i + 1;
        b->back[i] = seen(OWN_BACK + i, 0);
        b->enemy[i] = seen(FOE + i, !sees);
        b->enemy_back[i] = seen(FOE_BACK + i, !sees);
    }
    read_battles(b, side);
    b->hand_count = AiBrain_Window(HAND_SIZE);
    for (i = 0; i < b->hand_count; i++) b->hand[i] = card_info(gDuel_aActiveCards[HAND + i].card_id);
}

/* --- the play ------------------------------------------------------------- */

static HmOptions what_it_knows(const AiProfile *p)
{
    HmOptions o;
    memset(&o, 0, sizeof(o));
    o.hand = o.fusion = o.attacks = o.defense = o.effective = 1;
    o.trades = o.persistent_shield_attacks = o.blind_defense = o.effects = 1;
    o.guardian = p->skill >= AI_SKILL_STARS;
    o.spells = p->skill >= AI_SKILL_SPELLS;
    o.materials = 2 + p->skill / 34;
    o.budget = 2000 + 60 * p->skill;
    o.blind_risk = 50 - p->skill / 5;
    o.material_cost = 150;
    return o;
}

/* Whether the strongest monster the player shows beats all this side has. */
static int beaten(const HmBoard *b)
{
    int i, foe = 0, best = 0;
    for (i = 0; i < 5; i++) {
        if (b->enemy[i].id > 0 && b->enemy[i].attack > foe) foe = b->enemy[i].attack;
        if (b->own[i].attack > best) best = b->own[i].attack;
    }
    for (i = 0; i < b->hand_count; i++) if (b->hand[i].type < CARD_TYPE_MAGIC && b->hand[i].attack > best) best = b->hand[i].attack;
    return foe > best;
}

/* This turn's number, the same in its hand phase and in its field phase. */
static unsigned turn_number(void)
{
    return (unsigned)gDuel_aSideStates[0].rank.turns_taken << 8 | gDuel_aSideStates[1].rank.turns_taken;
}

/* Whether the opponent tries to fool the player this turn: half the time, a
 * magic card set as if it were a trap will do too. */
static int tricks(const AiProfile *p)
{
    const int roll = AiLevels_Roll(duel.seed, turn_number(), AI_ROLL_TRICK);
    return roll < p->tricks ? 1 + (roll < p->tricks / 2) : 0;
}

static AiTurn this_turn(const AiProfile *p, const HmOptions *o, const HmBoard *b)
{
    const int side = gDuel_bActiveSide;
    const unsigned turn = turn_number();
    int left = deck_left(side);
    AiTurn t;
    memset(&t, 0, sizeof(t));
    if (AiLevels_Roll(duel.seed, turn, AI_ROLL_FUSE) < p->fuse) {
        /* Every card it fuses is one its deck runs out sooner by, and a
           player without cards has lost. */
        t.cards = left < 10 ? 0 : left < 20 ? 2 : o->materials;
        /* With the player's own odds there is no turn without fusions: near
           the end of the deck it makes the one that turns the table. */
        if (p->level == AI_LEVEL_FAIR && left < 10 && left > 1 && beaten(b)) t.cards = 2;
    }
    t.cap = p->cap;
    if (AiLevels_Roll(duel.seed, turn, AI_ROLL_DISTRACTED) < p->distracted)
        t.slip = 1 + AiLevels_Roll(duel.seed, turn, AI_ROLL_WHICH);
    t.walls = p->skill >= AI_SKILL_FIELD;
    t.traps = p->skill >= AI_SKILL_TRAPS;
    t.clears = p->level == AI_LEVEL_FAIR;
    t.tricks = tricks(p);
    return t;
}

int AiBrain_Run(int *result)
{
    const AiProfile *p;
    const u8 *script = gAiScript_State.script_base;
    HmOptions o;
    HmBoard board;
    HmDecision play;
    int field;
    /* Asked again while a script it left the decision to is under way. */
    if (!plays() || gAiScript_State.script_cursor != script) return 0;
    p = opponent();
    field = script == gAiScript_abFieldScript;
    if (p->level == AI_LEVEL_ORIGINAL || (!field && script != gFile_StagingBuffer.bytes)) return 0;
    AiPlanner_StarMatchup = star_matchup;
    o = what_it_knows(p);
    read_board(&board, p->sees);
    if (field && p->skill < AI_SKILL_FIELD) {
        /* The disc's script plays this one's field, but for one habit. */
        play = AiPlanner_Retreat(&board);
    } else if (field) {
        /* One in ambush is left as it is, as if it had already played. */
        const int lure = tricks(p) ? AiPlanner_Lure(&board, &o, &rules) : -1;
        if (lure >= 0) board.own[lure].flags |= HM_USED;
        play = AiPlanner_PlanField(&board, &o, &rules, 0);
    } else {
        AiTurn turn = this_turn(p, &o, &board);
        play = AiPlanner_Hand(&board, &o, &rules, &turn);
    }
    if (!play.result) return 0;
    memcpy(gAi_Selection.bytes, play.selection, sizeof(play.selection));
    LOG(LOG_DUEL_EFFECTS, "difficulty: duelist %d, %s: result %d, cards %d %d %d %d %d at %d, field %d to %d, defense %d",
        gDuel_bOpponentID, field ? "field" : "hand", play.result, play.selection[0], play.selection[1], play.selection[2],
        play.selection[3], play.selection[4], play.selection[6], play.selection[9], play.selection[10],
        play.selection[11]);
    *result = play.result;
    return 1;
}

/* --- save states ---------------------------------------------------------- */

void AiBrain_State(MemoriesState *state)
{
    const MemoriesStateField fields[] = {{&duel, sizeof(duel)}};
    if (!Memories_StateLoading(state)) {
        Memories_StateChunk(state, "ai-brain", fields, 1);
        return;
    }
    /* Without the chunk the duel of this session must not stay: the loaded
       one takes its level from the setting when its opponent next plays. */
    if (!Memories_StateChunk(state, "ai-brain", fields, 1)) memset(&duel, 0, sizeof(duel));
}
