/* The opponents' plans (ai_planner.h). */
#include "ai_planner.h"
#include "../../../mods/ai-hard-mode/planner.c"

/* A fusion must beat the strongest single card by this for each card it uses
 * past the first: two cards are not worth 50 ATK. */
#define GAIN_PER_CARD 100
/* How much better than the monster a magic card must be, in the planner's
 * points, to be played in its place. */
#define MAGIC_MARGIN 300
/* How far past everything this side has a monster must be for `clears` to
 * spend on it a card that destroys it: 100 more, and the next draw answers. */
#define WORTH_CLEARING 400
/* The planner's points from which a play ends the duel: what the card costs is
 * off HM_WIN, and all it fears to lose adds up to little more than half. */
#define WINNING (HM_WIN / 4 * 3)
/* How much more ATK than the monster it waits for one in ambush may have:
 * past this, the attack it gives up is worth more than the trick. */
#define AMBUSH_MARGIN 1000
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

/* Whether this opponent may make such a monster (AiTurn.cap). By the ATK of
 * the monster itself: what the terrain adds is the place's, and most of them
 * duel in the story on the field that suits their deck. */
static int allowed(const HmBoard *b, const HmRules *r, const AiTurn *turn, HmCard c)
{
    return !turn->cap || c.attack - r->terrain(c.type, b->terrain) <= turn->cap;
}

static void keep_fusion(FusionSearch *s, HmCard card, int count, int zone)
{
    Play play = {card, {0}, count, zone, zone >= 0, 0};
    int i, extra = zone >= 0 ? count : count - 1;
    if (!allowed(s->at.b, s->at.r, s->turn, card)) return;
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
        if (monster(joined) && !forced && (turn->cards < 2 || !allowed(b, r, turn, joined))) continue;
        gain = strength(out) - strength(b->own[z]);
        if (gain <= most) continue;
        most = gain;
        best = (Play){out, {i}, 1, z, monster(joined), 0};
    }
    return best;
}

/* The most ATK whose attack this set trap stops: the disc's six, House of
 * Adhesive Tape to Widespread Ruin, unless the rules know better. */
static int trap_limit(const HmRules *r, HmCard c)
{
    static const int limits[] = {500, 1000, 1500, 2000, 3000, 9999};
    if (c.type != 21) return 0;
    if (r->stops) return r->stops(c.id);
    return c.effect >= 681 && c.effect <= 686 ? limits[c.effect - 681] : 0;
}

/* The trap that would stop the opponent's strongest monster, if it is the
 * only one or another of ours still stands behind the trap: its place in the
 * hand, or -1. */
static int stopping_trap(const HmBoard *b, const HmRules *r)
{
    int i, foe = 0, foes = 0, best = -1, room = 0;
    for (i = 0; i < 5; i++) {
        if (b->enemy[i].id) foes++;
        if (b->enemy[i].id > 0) foe = max(foe, b->enemy[i].attack);
        if (!b->back[i].id) room = 1;
        else if (b->back[i].type == 21) return -1;
    }
    if (!room || !foe || (foes > 1 && !occupied(b->own))) return -1;
    for (i = 0; i < b->hand_count; i++) {
        /* The smallest that will do; one that only stops the attack is the
           last of them on the disc, and here. */
        if (trap_limit(r, b->hand[i]) < foe) continue;
        if (best < 0 || b->hand[i].effect < b->hand[best].effect) best = i;
    }
    return best;
}

/* The strongest monster the opponent shows, or -1. */
static int strongest_foe(const HmBoard *b)
{
    int i, top = -1;
    for (i = 0; i < 5; i++) if (b->enemy[i].id > 0 && (top < 0 || b->enemy[i].attack > b->enemy[top].attack)) top = i;
    return top;
}

/* Whether a magic card destroys the opponent's monster at `top`, as far as
 * anyone can tell: by what its own data says, and by what the disc's card it
 * plays as does. */
static int destroys(const HmBoard *b, const HmRules *r, HmCard c, int top)
{
    const HmCard foe = b->enemy[top];
    HmEffect list[HM_FX_MAX];
    int i, n = 0, alone = 0;
    if (c.type != 20) return 0;
    if (r->played) n = min(r->played(c.id, list, &alone), HM_FX_MAX);
    for (i = 0; i < n; i++)
        if (list[i].action == HM_DO_DESTROY && (list[i].target == HM_TARGET_OPPONENT || list[i].target == HM_TARGET_ALL) &&
            (fx_takes(b->enemy, &list[i]) & (1u << top))) return 1;
    return !alone && (c.effect == 336 || c.effect == 337 ||
                      (foe.id > 0 && ((c.effect == 661 && foe.attack >= 1500) || removal_type(c.effect) == foe.type)));
}

/* How much stronger that monster is than `play` and all there is in play. */
static int past_everything(const HmBoard *b, const Play *play, HmCard foe)
{
    int i, best = play->count ? play->card.attack : 0;
    for (i = 0; i < 5; i++) best = max(best, b->own[i].attack);
    return foe.attack - best;
}

/* The card that destroys the opponent's strongest, if that one is far past
 * what this side can put against it: its place in the hand, or -1. */
static int clearing_card(const HmBoard *b, const HmOptions *o, const HmRules *r, const Play *play)
{
    const int top = strongest_foe(b);
    int i, best = -1, most = 0, score, target, first;
    if (top < 0 || past_everything(b, play, b->enemy[top]) < WORTH_CLEARING) return -1;
    for (i = 0; i < b->hand_count; i++) if (destroys(b, r, b->hand[i], top)) {
        score = spell(b, o, r, b->hand[i], &target, &first);
        if (score > most) { most = score; best = i; }
    }
    return best;
}

/* The ritual that does more than `play` would, and that this turn may do: its
 * place in the hand, or -1. As a fusion must be, its monster is stronger by
 * GAIN_PER_CARD for each card more it takes from the hand; and it is no
 * answer to a monster that would only destroy it too. */
static int ritual_card(const HmBoard *b, const HmBoard *known, const HmOptions *o, const HmRules *r, const AiTurn *turn,
                       const Play *play)
{
    const int alone = play->count ? strength(play->card) - GAIN_PER_CARD * (play->count - 1) : 0;
    int i, first, best = -1, most = 0;
    if (!o->spells || !r->rite || occupied(b->back) == 5) return -1;
    for (i = 0; i < min(b->hand_count, 5); i++) if (b->hand[i].type == 22) {
        HmRite rite = {0, 0, 0};
        HmCard out;
        int gain;
        if (!r->rite(b->hand[i].id, &rite) || rite.hand >= o->materials) continue;
        out = fielded(b, o, r, r->card(rite.result));
        gain = strength(out) - GAIN_PER_CARD * rite.hand - alone;
        if (gain <= most || !allowed(b, r, turn, out)) continue;
        if (!survives(known, o, out) && !beats_one(b, o, out)) continue;
        if (rite_worth(b, o, r, b->hand[i], &first) <= 0) continue;
        most = gain;
        best = i;
    }
    return best;
}

/* A card that is no monster, played at once or set face down, on a free place
 * of the back row or over the first. */
static HmDecision lay(const HmBoard *b, int from, int down)
{
    HmDecision d = {{0}, 1, 0, 0};
    int i;
    for (i = 0; i < 5 && b->back[i].id; i++) {}
    d.selection[0] = (unsigned char)(from + 11);
    d.selection[6] = (unsigned char)(i < 5 ? i + 6 : 6);
    d.selection[8] = (unsigned char)down;
    return d;
}

/* Whether the attacks of this turn end the duel once that monster is down, as
 * far as anyone can tell: it may attack as it comes. */
static int wins(const HmBoard *b, const HmOptions *o, const Play *play)
{
    HmBoard next = *b;
    HmCard c = play->card;
    int i, zone = play->zone, most = c.attack + 500; /* what a star adds */
    if (!play->count) return 0;
    if (zone < 0) for (zone = 0; zone < 4 && b->own[zone].id; zone++) {}
    for (i = 0; i < 5; i++) if (i != zone && monster(b->own[i]) && !(b->own[i].flags & HM_USED)) most += b->own[i].attack + 500;
    if (most < b->enemy_lp) return 0;
    if (o->guardian && Hm_ChooseStar(b, o, c, b->pinned)) c.star = c.star2;
    put(&next, zone, c);
    return attacks(&next, o).score >= HM_WIN;
}

/* The opponent's strongest monster, when there is a trick to play on it: it
 * stands in attack, and neither side is held back from attacking. Or -1. */
static int prey(const HmBoard *b)
{
    const int top = strongest_foe(b);
    return top < 0 || b->pinned || b->enemy_pinned || (b->enemy[top].flags & HM_DEFENSE) ? -1 : top;
}

/* Whether everything the opponent shows would lose by attacking `c`, and its
 * strongest by little. An attack that ends the duel does not wait. */
static int ambushes(const HmBoard *b, HmCard c)
{
    const int top = prey(b);
    int i, over;
    if (top < 0) return 0;
    over = c.attack - b->enemy[top].attack;
    if (over <= 0 || over > AMBUSH_MARGIN || over >= b->enemy_lp) return 0;
    for (i = 0; i < 5; i++)
        if (b->enemy[i].id > 0 && b->enemy[i].attack + Hm_StarBonus(b->enemy[i].star, c.star) >= c.attack) return 0;
    return 1;
}

/* The hand's monster for an ambush, the strongest that will do, if none in
 * play could simply win the fight: its place in the hand, or -1. */
static int ambusher(const HmBoard *b, const HmOptions *o, const HmCard *hand, const int *order, int n)
{
    const int top = prey(b);
    int i;
    if (top < 0) return -1;
    for (i = 0; i < 5; i++) if (monster(b->own[i]) && b->own[i].attack > b->enemy[top].attack) return -1;
    for (i = 0; i < n; i++) {
        HmCard c = hand[order[i]];
        if (o->guardian && Hm_ChooseStar(b, o, c, b->pinned)) c.star = c.star2;
        if (ambushes(b, c)) return order[i];
    }
    return -1;
}

/* A magic card that does nothing now, to set as if it were a trap while this
 * side's best holds the field and its back row is empty: its place in the
 * hand, or -1. It can still be played from there when it is of use. */
static int false_trap(const HmBoard *b, const HmOptions *o, const HmRules *r)
{
    const int top = strongest_foe(b);
    int i, best = 0, target, first;
    for (i = 0; i < 5; i++) {
        if (b->back[i].id) return -1;
        if (monster(b->own[i])) best = max(best, b->own[i].attack);
    }
    if (top < 0 || best < b->enemy[top].attack) return -1;
    for (i = 0; i < b->hand_count; i++)
        if ((b->hand[i].type == 20 || b->hand[i].type == 22) && spell(b, o, r, b->hand[i], &target, &first) <= 0) return i;
    return -1;
}

int AiPlanner_Lure(const HmBoard *b, const HmOptions *o, const HmRules *r)
{
    const int top = prey(b);
    int i, able = 0, foes = 0, limit = 0, ambush = -1, bait = -1, target, first;
    if (top < 0) return -1;
    /* Nobody waits who can win the duel now. */
    s_plan_rules = r;
    if (attacks(b, o).score >= HM_WIN) return -1;
    for (i = 0; o->spells && i < 5; i++)
        if (b->back[i].id && !(b->back[i].flags & HM_USED) && spell(b, o, r, b->back[i], &target, &first) > WINNING) return -1;
    for (i = 0; i < 5; i++) {
        const HmCard c = b->own[i];
        const int hidden = (c.flags & HM_DOWN) && !(c.flags & HM_DEFENSE);
        foes += b->enemy[i].id != 0;
        limit = max(limit, trap_limit(r, b->back[i]));
        if (!monster(c) || (c.flags & HM_USED)) continue;
        if (c.attack > b->enemy[top].attack) {
            able++;
            if (hidden && ambushes(b, c)) ambush = i;
        } else if (hidden && (bait < 0 || c.attack > b->own[bait].attack)) bait = i;
    }
    if (able) return able == 1 ? ambush : -1;           /* two that win the fight win it now */
    return foes == 1 && limit >= b->enemy[top].attack ? bait : -1; /* a trap stops one attack */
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

/* The strongest monster the hand makes: one of its cards, or the fusion that
 * is worth more than it; `first` is the place of the strongest card. */
static Play strongest_play(const HmBoard *b, const HmOptions *o, const HmRules *r, const AiTurn *turn,
                           const HmCard *hand, int first)
{
    Play play = {hand[first], {first}, 1, -1, 0, 0}, fusion;
    if (!free_zone(b)) play = best_replacement(b, o, r, turn, hand, 0);
    fusion = best_fusion(b, o, r, turn, hand, &play);
    return fusion.count ? fusion : play;
}

HmDecision AiPlanner_Hand(const HmBoard *b, const HmOptions *o, const HmRules *r, const AiTurn *turn)
{
    const HmBoard known = shown(b);
    HmBoard rest;
    HmCard hand[HM_HAND];
    HmOptions plain = *o;
    HmDecision mine = {{0}, 0, 0, 0}, magic;
    Play play = {{0}, {0}, 0, -1, 0, 0};
    int order[HM_HAND], n, i, from, room = free_zone(b), slips;

    s_plan_rules = r;
    for (i = 0; i < b->hand_count; i++) hand[i] = fielded(b, o, r, b->hand[i]);
    n = by_strength(b, hand, order);
    slips = turn->slip && n > 1;
    /* What the planner makes of the hand's other cards. A ritual that can be
       done now is not one of them: whether to do it is ritual_card's to say. */
    rest = *b;
    for (i = 0; i < b->hand_count; i++) {
        HmRite now = {0, 0, 0};
        if (monster(b->hand[i]) || (b->hand[i].type == 22 && r->rite && r->rite(b->hand[i].id, &now))) rest.hand[i] = (HmCard){0};
    }
    plain.fusion = 0;
    magic = Hm_PlanHand(&rest, &plain, r);
    /* What ends the duel now is played before anything else is thought of. */
    if (magic.score > WINNING && !magic.selection[8]) return magic;
    if (n && !slips) {
        play = strongest_play(b, o, r, turn, hand, order[0]);
        if (wins(b, o, &play)) return decision(b, o, r, &play);
        /* Or one that is not its strongest: an attacker in place of a wall,
           a star that beats what stands in the way. */
        for (i = 0; room && i < n; i++) {
            const Play other = {hand[order[i]], {order[i]}, 1, -1, 0, 0};
            if (wins(b, o, &other)) return decision(b, o, r, &other);
        }
    }
    if (turn->tricks) {
        if (room && (from = ambusher(b, o, hand, order, n)) >= 0) {
            play = (Play){hand[from], {from}, 1, -1, 0, 0};
            return decision(b, o, r, &play);
        }
        if (turn->tricks > 1 && (from = false_trap(b, o, r)) >= 0) return lay(b, from, 1);
    }
    if (slips) {
        /* Not its day: a monster, but not the best one. */
        from = order[1 + (turn->slip - 1) % (n - 1)];
        play = (Play){hand[from], {from}, 1, -1, 0, 0};
        if (!room) play = best_replacement(b, o, r, turn, hand, 0);
    } else if (n) {
        if ((from = ritual_card(b, &known, o, r, turn, &play)) >= 0) return lay(b, from, 1);
        if (turn->clears && (from = clearing_card(b, o, r, &play)) >= 0) return lay(b, from, 0);
        /* Against a monster it sees, and can neither beat nor survive, the
           wall that holds, or the trap that stops it, is the strongest card
           it has. */
        if (play.count && room && !b->enemy_pinned && !survives(&known, o, play.card) && !beats_one(b, o, play.card)) {
            for (i = 0; turn->walls && i < n; i++) if (survives(&known, o, hand[order[i]])) {
                play = (Play){hand[order[i]], {order[i]}, 1, -1, 0, 0};
                break;
            }
            if (turn->traps && (!turn->walls || i == n) && (from = stopping_trap(b, r)) >= 0) {
                return lay(b, from, 1);
            }
        }
    }
    if (!n && (from = ritual_card(b, &known, o, r, turn, &play)) >= 0) return lay(b, from, 1);
    if (!n && turn->clears && (from = clearing_card(b, o, r, &play)) >= 0) return lay(b, from, 0);
    /* A card that would destroy a single monster is kept for a stronger one. */
    if (turn->clears && play.count && occupied(b->enemy) == 1) {
        int foe = 0;
        while (!b->enemy[foe].id) foe++;
        for (i = 0; i < b->hand_count; i++) if (destroys(b, r, b->hand[i], foe)) rest.hand[i] = (HmCard){0};
        magic = Hm_PlanHand(&rest, &plain, r);
    }
    /* The other cards' best: played when it does more, at once, than the
       monster would; or when no monster can be. */
    if (!play.count) {
        if (magic.result) return magic;
        if (n) {
            play = best_replacement(b, o, r, turn, hand, 1);
            return decision(b, o, r, &play);
        }
        /* Nothing in the hand but rituals better left for later. */
        for (i = 0; i < b->hand_count; i++) if (b->hand[i].id) return lay(b, i, 1);
        return magic;
    }
    mine = decision(b, o, r, &play);
    if (magic.result && !magic.selection[8] && magic.score > mine.score + MAGIC_MARGIN) return magic;
    return mine;
}

HmDecision AiPlanner_Retreat(const HmBoard *b)
{
    HmDecision d = {{0}, 0, 0, 0};
    int i, j;
    for (i = 0; i < 5; i++) {
        const HmCard c = b->own[i];
        int beaten = 0, beats = 0;
        if (!c.id || (c.flags & (HM_USED | HM_DEFENSE)) || !stays(c.effect)) continue;
        for (j = 0; j < 5; j++) if (b->enemy[j].id > 0) {
            const HmCard e = b->enemy[j];
            beaten |= e.attack + Hm_StarBonus(e.star, c.star) > c.attack;
            beats |= !b->pinned && c.attack + Hm_StarBonus(c.star, e.star) > ((e.flags & HM_DEFENSE) ? e.defense : e.attack);
        }
        if (!beaten || beats) continue;
        d.result = 2;
        d.selection[9] = (unsigned char)(i + 1);
        d.selection[11] = 1;
        break;
    }
    return d;
}
