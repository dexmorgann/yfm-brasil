/* The opponents' plans (ai_planner.h). */
#include "ai_planner.h"
#include "../../../mods/ai-hard-mode/planner.c"

/* A fusion must beat the strongest single card by this for each card it uses
 * past the first: two cards are not worth 50 ATK. */
#define GAIN_PER_CARD 100
/* How much better than the monster a magic card must be, in the planner's
 * points, to be played in its place. */
#define MAGIC_MARGIN 300
/* A monster is as strong as its ATK, and a wall as its DEF less this: 0/3000
 * comes before 1400/1200, but not before 1800/1000. */
#define WALL_DISCOUNT 1500

typedef struct {
    HmCard card;   /* the monster it ends in, as strong as it is on this field */
    int path[5];   /* the hand's cards, in the order they are put down */
    int count;     /* how many: 0 for no play */
    int zone;      /* the own monster it is put on, -1 for a free zone */
    int joined;    /* whether that monster is part of the fusion, rather than replaced */
    int waste;     /* what its cards are worth in the hand */
} Play;

typedef struct {
    HandSearch at;
    const AiTurn *turn;
    Play best;
    int least;     /* the ATK the first card's play already has */
    int depth;
} FusionSearch;

static int strength(HmCard c) { return max(c.attack, c.defense - WALL_DISCOUNT); }

static HmCard as_played(const HmBoard *b, const HmOptions *o, const HmRules *r, HmCard c)
{
    if (o->effective && monster(c)) {
        int bonus = r->terrain(c.type, b->terrain);
        c.attack = clamp(c.attack + bonus);
        c.defense = clamp(c.defense + bonus);
    }
    return c;
}

/* The hand's monsters from the strongest down, equal ones in hand order: how
 * many, with their places in `order`. */
static int by_strength(const HmBoard *b, const HmCard *hand, int *order)
{
    int i, j, n = 0;
    for (i = 0; i < b->hand_count; i++) {
        if (!monster(hand[i])) continue;
        for (j = n++; j; j--) {
            HmCard a = hand[order[j - 1]], c = hand[i];
            if (strength(a) > strength(c) || (strength(a) == strength(c) && a.defense >= c.defense)) break;
            order[j] = order[j - 1];
        }
        order[j] = i;
    }
    return n;
}

static int free_zone(const HmBoard *b)
{
    int i;
    for (i = 0; i < 5; i++) if (!b->own[i].id) return 1;
    return 0;
}

/* The board without the player's cards nobody has seen. Nearly every card goes
 * down face down, so taking each for an ordinary monster would keep the
 * strongest of the hand in it for most of a duel. */
static HmBoard shown(const HmBoard *b)
{
    HmBoard known = *b;
    int i;
    for (i = 0; i < 5; i++) if (known.enemy[i].id < 0) known.enemy[i] = (HmCard){0};
    return known;
}

/* Whether the monster, in its safer stance, survives everything on the
 * opponent's side of this board. */
static int survives(const HmBoard *b, const HmOptions *o, HmCard c)
{
    if (o->guardian && Hm_ChooseStar(b, o, c, b->pinned)) c.star = c.star2;
    return !min(safety(b, c, 0), safety(b, c, 1));
}

/* Whether it can destroy something the opponent shows. */
static int beats_one(const HmBoard *b, const HmOptions *o, HmCard c)
{
    int i;
    if (b->pinned) return 0;
    if (o->guardian && Hm_ChooseStar(b, o, c, b->pinned)) c.star = c.star2;
    for (i = 0; i < 5; i++) if (b->enemy[i].id > 0) {
        HmCard e = b->enemy[i];
        if (c.attack + Hm_StarBonus(c.star, e.star) > ((e.flags & HM_DEFENSE) ? e.defense : e.attack)) return 1;
    }
    return 0;
}

static void keep_fusion(FusionSearch *s, HmCard card, int count, int zone)
{
    Play play = {card, {0}, count, zone, zone >= 0, 0};
    int i, extra = zone >= 0 ? count : count - 1;
    if (s->turn->cap && card.attack > s->turn->cap) return;
    if (card.attack < s->least + GAIN_PER_CARD * extra) return;
    for (i = 0; i < count; i++) {
        play.path[i] = s->at.path[i];
        play.waste += Hm_KeepValue(s->at.b->hand[play.path[i]]);
    }
    /* The strongest; then the one that takes fewer cards; then the one that
       takes the cheaper ones. */
    if (s->best.count) {
        if (card.attack < s->best.card.attack) return;
        if (card.attack == s->best.card.attack &&
            (count > s->best.count || (count == s->best.count && play.waste >= s->best.waste))) return;
    }
    s->best = play;
}

static void fuse(FusionSearch *s, HmCard card, unsigned used, int count, int zone, int equipped)
{
    int i;
    if (count >= s->depth) return;
    for (i = 0; i < s->at.b->hand_count && s->at.nodes < s->at.o->budget; i++) {
        HmCard next, with = s->at.b->hand[i];
        int equip = with.type == 23;
        /* One equip a stack, and none by itself on a monster already in
           play: that is the magic planner's business. */
        if ((used & (1u << i)) || (equip && (equipped || (zone >= 0 && !count)))) continue;
        s->at.nodes++;
        next = combine(&s->at, card, with);
        if (!monster(next)) continue;
        s->at.path[count] = i;
        if (count + 1 == s->depth) keep_fusion(s, next, count + 1, zone);
        fuse(s, next, used | (1u << i), count + 1, zone, equipped || equip);
    }
}

/* The best fusion this turn may make, compared with playing `single`. Every
 * pair is tried before any three cards, so the budget never hides one. */
static Play best_fusion(const HmBoard *b, const HmOptions *o, const HmRules *r, const AiTurn *turn,
                        const HmCard *hand, const Play *single)
{
    FusionSearch s = {{b, o, r, {{0}, 0, 0, 0}, 0, {0}}, turn, {{0}, {0}, 0, -1, 0, 0}, 0, 0};
    int cards = min(min(turn->cards, 5), b->hand_count), alone = single->count ? single->card.attack : 0;
    int i, foe = 0, room = free_zone(b), mine = alone;
    for (i = 0; i < 5; i++) {
        if (b->enemy[i].id > 0) foe = max(foe, b->enemy[i].attack);
        mine = max(mine, b->own[i].attack);
    }
    for (s.depth = 1; s.depth <= cards; s.depth++) {
        s.least = alone;
        if (s.depth > 1) for (i = 0; room && i < b->hand_count; i++) if (monster(hand[i])) {
            s.at.path[0] = i;
            fuse(&s, hand[i], 1u << i, 1, -1, 0);
        }
        /* With a monster already in play: when there is no room for another,
           or when nothing here stands up to the opponent's strongest and the
           fusion does. */
        for (i = 0; i < 5; i++) if (monster(b->own[i])) {
            Play before = s.best;
            s.least = max(alone, b->own[i].attack);
            fuse(&s, b->own[i], 0, 0, i, 0);
            if (room && !(mine < foe && s.best.card.attack >= foe)) s.best = before;
        }
    }
    return s.best;
}

/* The best a full field can become: the hand's monster in the place of one
 * that is weaker, or, on a turn that fuses, together with it. `forced`: one
 * has to come down whatever it costs, so the least harm is taken. */
static Play best_replacement(const HmBoard *b, const HmOptions *o, const HmRules *r, const AiTurn *turn,
                             const HmCard *hand, int forced)
{
    HandSearch s = {b, o, r, {{0}, 0, 0, 0}, 0, {0}};
    Play best = {{0}, {0}, 0, -1, 0, 0};
    int i, z, gain, most = forced ? -0x7FFF : GAIN_PER_CARD - 1;
    for (i = 0; i < b->hand_count; i++) for (z = 0; monster(hand[i]) && z < 5; z++) {
        HmCard joined = combine(&s, b->own[z], b->hand[i]), out = monster(joined) ? joined : hand[i];
        if (monster(joined) && !forced && (turn->cards < 2 || (turn->cap && joined.attack > turn->cap))) continue;
        gain = strength(out) - strength(b->own[z]);
        if (gain <= most) continue;
        most = gain;
        best = (Play){out, {i}, 1, z, monster(joined), 0};
    }
    return best;
}

/* The trap that would stop the opponent's strongest monster, if it is the
 * only one or another of ours still stands behind the trap: its place in the
 * hand, or -1. */
static int stopping_trap(const HmBoard *b)
{
    static const int limits[] = {500, 1000, 1500, 2000, 3000, 9999}; /* House of Adhesive Tape to Widespread Ruin */
    int i, foe = 0, foes = 0, best = -1, room = 0;
    for (i = 0; i < 5; i++) {
        if (b->enemy[i].id) foes++;
        if (b->enemy[i].id > 0) foe = max(foe, b->enemy[i].attack);
        if (!b->back[i].id) room = 1;
        else if (b->back[i].type == 21) return -1;
    }
    if (!room || !foe || (foes > 1 && !occupied(b->own))) return -1;
    for (i = 0; i < b->hand_count; i++) {
        int limit = b->hand[i].type == 21 ? b->hand[i].effect - 681 : -1;
        if (limit < 0 || limit > 5 || limits[limit] < foe) continue;
        if (best < 0 || b->hand[i].effect < b->hand[best].effect) best = i;
    }
    return best;
}

/* The game's twelve bytes for a monster's play, and the planner's score of it. */
static HmDecision decision(const HmBoard *b, const HmOptions *o, const HmRules *r, const Play *play)
{
    HandSearch s = {b, o, r, {{0}, 0, 0, 0}, 0, {0}};
    int i;
    for (i = 0; i < play->count; i++) s.path[i] = play->path[i];
    consider_monster(&s, play->card, play->count, play->zone);
    /* Face down, but for a fusion with a monster the opponent has seen. */
    s.best.selection[8] = !play->joined;
    return s.best;
}

HmDecision AiPlanner_Hand(const HmBoard *b, const HmOptions *o, const HmRules *r, const AiTurn *turn)
{
    const HmBoard known = shown(b);
    HmBoard rest;
    HmCard hand[HM_HAND];
    HmOptions plain = *o;
    HmDecision mine = {{0}, 0, 0, 0}, magic;
    Play play = {{0}, {0}, 0, -1, 0, 0};
    int order[HM_HAND], n, i, from, room = free_zone(b);

    s_plan_rules = r;
    for (i = 0; i < b->hand_count; i++) hand[i] = as_played(b, o, r, b->hand[i]);
    n = by_strength(b, hand, order);
    if (n && turn->slip && n > 1) {
        /* Not its day: a monster, but not the best one. */
        from = order[1 + (turn->slip - 1) % (n - 1)];
        play = (Play){hand[from], {from}, 1, -1, 0, 0};
        if (!room) play = best_replacement(b, o, r, turn, hand, 0);
    } else if (n) {
        Play fusion;
        play = (Play){hand[order[0]], {order[0]}, 1, -1, 0, 0};
        if (!room) play = best_replacement(b, o, r, turn, hand, 0);
        fusion = best_fusion(b, o, r, turn, hand, &play);
        if (fusion.count) play = fusion;
        /* Against a monster it sees, and can neither beat nor survive, the
           wall that holds, or the trap that stops it, is the strongest card
           it has. */
        if (play.count && room && !b->enemy_pinned && !survives(&known, o, play.card) && !beats_one(b, o, play.card)) {
            for (i = 0; turn->walls && i < n; i++) if (survives(&known, o, hand[order[i]])) {
                play = (Play){hand[order[i]], {order[i]}, 1, -1, 0, 0};
                break;
            }
            if (turn->traps && (!turn->walls || i == n) && (from = stopping_trap(b)) >= 0) {
                mine.result = 1;
                mine.selection[0] = (unsigned char)(from + 11);
                for (i = 0; b->back[i].id; i++) {}
                mine.selection[6] = (unsigned char)(i + 6);
                mine.selection[8] = 1;
                return mine;
            }
        }
    }
    /* What the planner makes of the hand's other cards: played when it does
       more, at once, than the monster would; or when no monster can be. */
    rest = *b;
    for (i = 0; i < b->hand_count; i++) if (monster(b->hand[i])) rest.hand[i] = (HmCard){0};
    plain.fusion = 0;
    magic = Hm_PlanHand(&rest, &plain, r);
    if (!play.count) {
        if (magic.result || !n) return magic;
        play = best_replacement(b, o, r, turn, hand, 1);
        return decision(b, o, r, &play);
    }
    mine = decision(b, o, r, &play);
    if (magic.result && !magic.selection[8] && magic.score > mine.score + MAGIC_MARGIN) return magic;
    return mine;
}
