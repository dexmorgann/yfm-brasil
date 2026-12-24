/* Duelos inteiros entre dois lados que jogam com a IA do próprio jogo (src/pc/cards/ai_planner.c e ai_levels.c), sem o jogo:
 * as cartas e os decks vêm das tabelas que tabelas.py escreve, e as regras de um duelo estão aqui. Mede em segundos o que uma
 * mudança num deck, numa carta ou num nível faz com as vitórias. Quem o compila, roda e mostra os números é simular.py.
 *
 *     duelo TABELAS DECKS NIVEL DUELOS [chave=valor | adversário | adversário:campo]...
 *
 * O lado 0 é quem joga: começa, não ataca no primeiro turno e joga sempre bem (a mesma IA, com a habilidade 100). O lado 1 é o
 * adversário, no nível pedido. DECKS são linhas "carta quantas": 40 cartas, ou várias vezes 40, e cada duelo usa as 40 seguintes.
 * As chaves: campo (0 a 6, o de quem não diz o seu), disco=1 (o deck que o adversário tem no disco, e não o nosso), jogador (a
 * habilidade de quem joga), habilidade, funde e truques (no lugar dos do nível), sorte (outra, para outros duelos) e narra=1
 * (conta o duelo, turno a turno).
 *
 * Sai uma linha por adversário, com tabulações: nome, posição na escada (0 a 100), duelos, vitórias, duelos sem fim, turnos, e
 * as contas do enum CONTAS, primeiro as dele, depois as de quem joga.
 *
 * As tabelas, um registro por linha:
 *     C carta tipo atk def estrela estrela efeito    efeito: a carta do disco que ela imita
 *     N carta nome
 *     F carta carta resultado
 *     E equipamento monstro +atk +def
 *     M monstro tipo +atk                            por monstro desse tipo à mostra do outro lado
 *     S monstro 1 tipo todos 0 | 2 -1 0 menos        ao descer à mostra: destrói o mais forte (ou todos) do tipo, ou enfraquece
 *     X monstro                                      quem luta com ele cai, e ele também
 *     P magia ação qual sozinha                      o que uma magia nova faz; sozinha: no lugar do efeito do disco
 *     T armadilha 1|2                                além de parar o ataque, devolve o dano (1) ou cura (2)
 *     R ritual resultado cCARTA|tTIPO...             o que ele pede: aquela carta, ou qualquer uma do tipo
 *     D nosso|disco quem quantas nome carta:peso...  quem: o número do adversário no disco, negativo para o rival que vem antes dele */
#include "pc/cards/ai_levels.h"
#include "pc/cards/ai_planner.h"
#include "pc/cards/ai_planner.c"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { MAX_CARTAS = 1024, NO_DECK = 40, MAX_DECKS = 256, VIDA = 8000, SEM_FIM = 200, PASSO_DO_RIVAL = 3 /* RIVAL_STEP, ai_brain.c */ };
enum { MAGIA = 20, ARMADILHA, RITUAL, EQUIPAMENTO };          /* os tipos de carta; os de monstro vêm antes */
enum {                                                        /* cartas do disco que não são monstros */
    STOP_DEFENSE = 320, FOREST = 330, YAMI = 335, DARK_HOLE, RAIGEKI, CURA_200, CURA_5000 = 342, DANO_50, DANO_1000 = 347,
    SWORDS, SPELLBINDING_CIRCLE, DARK_PIERCING_LIGHT, CRUSH_CARD = 661, SHADOW_SPELL = 669, FEATHER_DUSTER = 672,
    ADHESIVE_TAPE = 681, WIDESPREAD_RUIN = 686, GOBLIN_FAN, SIMOCHI, REVERSE_TRAP, FAKE_TRAP
};
/* O que se conta de cada lado, somado em todos os duelos. */
enum {
    FUSOES, NO_PRIMEIRO_TURNO, RITUAIS_FEITOS, DESTRUIDOS /* por magia ou efeito */, DERRUBADOS /* por armadilha */,
    ATAQUES_PARADOS, EQUIPES_VIRADOS /* Reverse Trap */, LEVADOS_JUNTO, POSTOS_EM_DEFESA, TURNOS_COM_3000, TURNOS, CONTAS
};

typedef struct { int resultado, quantos, qual[5]; char como[5]; } Ritual;
typedef struct {
    int mao[5], deck[NO_DECK], compradas, vida, presa /* turnos sem poder atacar: Swords of Revealing Light */, turnos;
    HmCard monstros[5], fundo[5];
    AiProfile perfil;
} Lado;

static HmCard cartas[MAX_CARTAS];
static char nomes[MAX_CARTAS][40];
static unsigned short fusoes[MAX_CARTAS][MAX_CARTAS];
static struct { short serve, ataque, defesa; } equipa[MAX_CARTAS][MAX_CARTAS];
static struct { int tipo, ataque; } cacador[MAX_CARTAS];
static struct { int faz, tipo, todos, menos; } ao_descer[MAX_CARTAS];
static struct { int tem, sozinha; HmEffect faz; } magia_nova[MAX_CARTAS];
static int devolve[MAX_CARTAS];
static Ritual rituais[MAX_CARTAS];

static Lado lados[2];
static int terreno, vez, narra;
static unsigned semente;                                      /* a do duelo, de que saem os sorteios da IA */
static long contas[2][CONTAS];

static unsigned long long sorte;
static unsigned sortear(unsigned n)
{
    sorte ^= sorte << 13;
    sorte ^= sorte >> 7;
    sorte ^= sorte << 17;
    return (unsigned)((sorte >> 11) % n);
}

/* --- o que a IA pergunta das cartas (HmRules) ----------------------------- */

static HmCard carta(int id) { return cartas[id > 0 && id < MAX_CARTAS ? id : 0]; }
static int fusao(int a, int b) { return fusoes[a][b]; }
static int serve(int equipamento, int monstro) { return equipa[equipamento][monstro].serve; }
static void bonus(int equipamento, int monstro, int *ataque, int *defesa)
{
    *ataque = equipa[equipamento][monstro].ataque;
    *defesa = equipa[equipamento][monstro].defesa;
}

static int do_terreno(int tipo, int qual)
{
    static const signed char passos[MAGIA][6] = {             /* Forest, Wasteland, Mountain, Sogen, Umi, Yami */
        {0, 0, 1}, {0, 0, 0, 0, 0, 1}, {0, 1}, {0, 0, 0, 1}, {1, 0, 0, 1}, {1}, {0, 0, 1}, {0, 0, 0, 0, 0, 1},
        {0, 0, 0, 0, 0, -1}, {1}, {0, 1}, {0}, {0, 0, 0, 0, 1}, {0, 0, 0, 0, 1}, {0, 0, 0, 0, -1}, {0, 0, 1, 0, 1},
        {0, 0, 0, 0, 1}, {0, 0, 0, 0, -1}, {0, 1}, {1}};
    return tipo >= 0 && tipo < MAGIA && qual >= 1 && qual <= 6 ? passos[tipo][qual - 1] * 500 : 0;
}

static int efeitos(int id, HmEffect *out)
{
    int n = 0;
    if (id <= 0) return 0;
    if (cacador[id].ataque)
        out[n++] = (HmEffect){.when = HM_WHEN_FACE_UP, .action = HM_DO_BOOST, .target = HM_TARGET_SELF, .attack = (short)cacador[id].ataque,
                              .each = HM_EACH_OPPONENT, .each_of = (unsigned char)(cacador[id].tipo + 1)};
    if (ao_descer[id].faz == 1)
        out[n++] = (HmEffect){.when = HM_WHEN_SUMMON, .action = HM_DO_DESTROY, .target = HM_TARGET_OPPONENT,
                              .which = ao_descer[id].todos ? HM_WHICH_ALL : HM_WHICH_STRONGEST, .of = (unsigned char)(ao_descer[id].tipo + 1)};
    if (ao_descer[id].faz == 2)
        out[n++] = (HmEffect){.when = HM_WHEN_SUMMON, .action = HM_DO_BOOST, .target = HM_TARGET_OPPONENT,
                              .attack = (short)-ao_descer[id].menos, .defense = (short)-ao_descer[id].menos};
    return n;
}

static int jogada(int id, HmEffect *out, int *sozinha)
{
    *sozinha = magia_nova[id].sozinha;
    if (magia_nova[id].tem) out[0] = magia_nova[id].faz;
    return magia_nova[id].tem;
}

/* O maior ATK cujo ataque uma armadilha para, ou 0. */
static int limite(int id)
{
    static const int do_disco[] = {500, 1000, 1500, 2000, 3000, 99999};
    const int efeito = cartas[id].effect;
    if (cartas[id].type != ARMADILHA) return 0;
    return efeito >= ADHESIVE_TAPE && efeito <= WIDESPREAD_RUIN ? do_disco[efeito - ADHESIVE_TAPE] : efeito == FAKE_TRAP ? 99999 : 0;
}
static int para(int id) { return min(limite(id), 9999); }

/* O monstro que o ritual traz agora, ou 0, e os tributos: de cada um que ele pede, o mais fraco da mão ou, sem um, do campo. */
static int achar_ritual(const Lado *a, int id, unsigned *da_mao, unsigned *da_mesa)
{
    const Ritual *r = &rituais[id];
    int i, k, livre = 0;
    *da_mao = *da_mesa = 0;
    for (k = 0; k < r->quantos; k++) {
        int melhor = -1, menor = 0, mesa;
        for (mesa = 0; mesa < 2 && melhor < 0; mesa++) for (i = 0; i < 5; i++) {
            const HmCard c = mesa ? a->monstros[i] : carta(a->mao[i]);
            if (!c.id || c.type >= MAGIA || (mesa ? *da_mesa : *da_mao) >> i & 1) continue;
            if ((r->como[k] == 'c' ? c.id : c.type) != r->qual[k] || (melhor >= 0 && c.attack >= menor)) continue;
            melhor = i;
            menor = c.attack;
        }
        if (melhor < 0) return 0;
        *(mesa > 1 ? da_mesa : da_mao) |= 1u << melhor;
    }
    for (i = 0; i < 5; i++) livre |= !a->monstros[i].id;
    return livre || *da_mesa ? r->resultado : 0;
}

/* Cada carta que ele tira da mão é uma a menos no deck, e quem não tem o que comprar perde; e o monstro não passa do limite das
 * fusões deste adversário (rite, ai_brain.c). */
static int rito(int id, HmRite *out)
{
    const int no_deck = NO_DECK - lados[vez].compradas, teto = lados[vez].perfil.cap;
    unsigned da_mao;
    out->result = achar_ritual(&lados[vez], id, &da_mao, &out->field);
    for (out->hand = 0; da_mao; da_mao >>= 1) out->hand += da_mao & 1;
    if (out->hand > (no_deck < 10 ? 0 : no_deck < 20 ? 1 : 5)) out->result = 0;
    if (teto && out->result && carta(out->result).attack > teto) out->result = 0;
    return out->result != 0;
}
static int ritual(int id) { HmRite r; return rito(id, &r) ? r.result : 0; }

static const HmRules regras = {carta, fusao, serve, do_terreno, ritual, efeitos, bonus, jogada, para, rito};

/* --- o que cada lado vê --------------------------------------------------- */

/* O ATK de agora do monstro i. Um caçador à mostra ganha por presa à mostra do outro lado; numa batalha os dois se mostram
 * (`contra` é o lugar do outro, ou -1). */
static int ataque_de(int q, int i, int contra)
{
    const HmCard c = lados[q].monstros[i], *outros = lados[!q].monstros;
    int j, presas = 0;
    if (c.id && cacador[c.id].ataque && (!(c.flags & HM_DOWN) || contra >= 0)) for (j = 0; j < 5; j++)
        presas += outros[j].id && outros[j].type == cacador[c.id].tipo && (!(outros[j].flags & HM_DOWN) || j == contra);
    return max(0, c.attack + presas * cacador[c.id].ataque);
}

/* O que o adversário sabe fazer, pela habilidade (options, ai_brain.c). */
static HmOptions sabe(const AiProfile *p)
{
    HmOptions o = {0};
    o.hand = o.fusion = o.attacks = o.defense = o.effective = o.trades = o.persistent_shield_attacks = o.blind_defense = o.effects = 1;
    o.guardian = p->skill >= AI_SKILL_STARS;
    o.spells = p->skill >= AI_SKILL_SPELLS;
    o.materials = 2 + p->skill / 34;
    o.budget = 2000 + 60 * p->skill;
    o.blind_risk = 50 - p->skill / 5;
    o.material_cost = 150;
    return o;
}

/* Uma carta virada do outro lado é só a posição dela. */
static HmCard desconhecida(HmCard c, int tipo)
{
    const HmCard d = {.id = -1, .type = tipo, .flags = c.flags};
    return d;
}

static void ver_mesa(HmBoard *b, int q)
{
    const Lado *a = &lados[q], *f = &lados[!q];
    int i;
    memset(b, 0, sizeof *b);
    b->terrain = terreno;
    b->spellbinding = 500;
    b->shadow_spell = 1000;
    b->lp = a->vida;
    b->max_lp = VIDA;
    b->enemy_lp = f->vida;
    b->pinned = a->presa > 0;
    b->enemy_pinned = f->presa > 1;
    for (i = 0; i < 5; i++) {
        b->own[i] = a->monstros[i];
        b->own[i].attack = ataque_de(q, i, -1);
        b->own[i].zone = b->own[i].id ? i + 1 : 0;
        b->own[i].flags |= cartas[b->own[i].id].flags & HM_DOOM;
        b->back[i] = a->fundo[i];
        b->enemy[i] = f->monstros[i];
        b->enemy_back[i] = f->fundo[i];
        if (b->enemy[i].id && !a->perfil.sees && b->enemy[i].flags & HM_DOWN) b->enemy[i] = desconhecida(b->enemy[i], 0);
        else {
            b->enemy[i].attack = ataque_de(!q, i, -1);
            b->enemy[i].flags |= cartas[b->enemy[i].id].flags & HM_DOOM;
        }
        if (b->enemy_back[i].id && !a->perfil.sees && b->enemy_back[i].flags & HM_DOWN)
            b->enemy_back[i] = desconhecida(b->enemy_back[i], ARMADILHA);
    }
    b->hand_count = min(a->perfil.window, 5 + NO_DECK - a->compradas);
    for (i = 0; i < b->hand_count; i++) b->hand[i] = carta(i < 5 ? a->mao[i] : a->deck[a->compradas + i - 5]);
}

static int sorteio_da_ia(int q, int pergunta)
{
    return AiLevels_Roll(semente + (unsigned)q * 7919u, (unsigned)lados[0].turnos << 8 | (unsigned)lados[1].turnos, pergunta);
}

/* Se nada do que ele tem segura o melhor monstro que vê (outmatched, ai_brain.c). */
static int dominado(const HmBoard *b)
{
    int i, dele = 0, meu = 0;
    for (i = 0; i < 5; i++) {
        if (b->enemy[i].id > 0) dele = max(dele, b->enemy[i].attack);
        meu = max(meu, b->own[i].attack);
    }
    for (i = 0; i < b->hand_count; i++) if (b->hand[i].type < MAGIA) meu = max(meu, b->hand[i].attack);
    return dele > meu;
}

static int truque(int q)
{
    const int r = sorteio_da_ia(q, AI_ROLL_TRICK), chance = lados[q].perfil.tricks;
    return r < chance ? 1 + (r < chance / 2) : 0;
}

/* --- as cartas em jogo ---------------------------------------------------- */

static void tirar(HmCard *c) { memset(c, 0, sizeof *c); }
static void destruir(int q, int i) { tirar(&lados[q].monstros[i]); contas[!q][DESTRUIDOS]++; }
static void ferir(int q, int quanto) { lados[q].vida -= quanto; }

/* A armadilha com este efeito que o lado tem posta, já gasta, ou não. */
static int saltou(int q, int efeito)
{
    int i;
    for (i = 0; i < 5; i++) if (lados[q].fundo[i].type == ARMADILHA && lados[q].fundo[i].effect == efeito) {
        tirar(&lados[q].fundo[i]);
        return 1;
    }
    return 0;
}

static void curar(int q, int quanto)
{
    if (saltou(!q, SIMOCHI)) ferir(q, quanto);
    else lados[q].vida = min(VIDA, lados[q].vida + quanto);
}

/* Os equipamentos de uma jogada, todos juntos: uma Reverse Trap do outro lado os tira em dobro. */
static void equipar(HmCard *c, int ataque, int defesa, int dono)
{
    const int menos = (ataque || defesa) && saltou(!dono, REVERSE_TRAP);
    contas[!dono][EQUIPES_VIRADOS] += menos;
    c->attack += menos ? -ataque : ataque;
    c->defense += menos ? -defesa : defesa;
}

static HmCard em_campo(int id)
{
    HmCard c = carta(id);
    c.attack += do_terreno(c.type, terreno);
    c.defense += do_terreno(c.type, terreno);
    return c;
}

/* O mais forte do lado q: de um tipo (-1: de qualquer um) e, com `de_pe`, fora da defesa. -1 se não há. */
static int mais_forte(int q, int tipo, int de_pe)
{
    int i, melhor = -1;
    for (i = 0; i < 5; i++) {
        const HmCard c = lados[q].monstros[i];
        if (!c.id || (tipo >= 0 && c.type != tipo) || (de_pe && c.flags & HM_DEFENSE)) continue;
        if (melhor < 0 || c.attack > lados[q].monstros[melhor].attack) melhor = i;
    }
    return melhor;
}

static void mudar_terreno(int novo)
{
    int q, i;
    for (q = 0; q < 2; q++) for (i = 0; i < 5; i++) if (lados[q].monstros[i].id) {
        HmCard *c = &lados[q].monstros[i];
        const int muda = do_terreno(c->type, novo) - do_terreno(c->type, terreno);
        c->attack += muda;
        c->defense += muda;
    }
    terreno = novo;
}

static void enfraquecer(int q, int menos)
{
    int i;
    for (i = 0; i < 5; i++) if (lados[q].monstros[i].id) {
        lados[q].monstros[i].attack -= menos;
        lados[q].monstros[i].defense -= menos;
    }
}

/* Uma magia ou um equipamento posto direto num monstro (`zona`, 1 a 5). */
static void usar(int q, int id, int zona)
{
    static const int cura[] = {200, 500, 1000, 2000, 5000}, dano[] = {50, 100, 200, 500, 1000};
    Lado *a = &lados[q], *f = &lados[!q];
    const int efeito = cartas[id].effect, tipo = removal_type(efeito);
    int i;
    if (cartas[id].type == EQUIPAMENTO) {
        HmCard *c = zona >= 1 && zona <= 5 ? &a->monstros[zona - 1] : NULL;
        if (c && c->id && serve(id, c->id)) equipar(c, equipa[id][c->id].ataque, equipa[id][c->id].defesa, q);
        return;
    }
    if (magia_nova[id].tem) {
        const int defesa = magia_nova[id].faz.action == HM_DO_DEFENSE, alvo = mais_forte(!q, -1, defesa);
        if (alvo >= 0 && defesa) { f->monstros[alvo].flags |= HM_DEFENSE; contas[q][POSTOS_EM_DEFESA]++; }
        else if (alvo >= 0) destruir(!q, alvo);
        if (magia_nova[id].sozinha) return;
    }
    if (efeito >= DANO_50 && efeito <= DANO_1000) ferir(saltou(!q, GOBLIN_FAN) ? q : !q, dano[efeito - DANO_50]);
    else if (efeito >= CURA_200 && efeito <= CURA_5000) curar(q, cura[efeito - CURA_200]);
    else if (efeito >= FOREST && efeito <= YAMI) mudar_terreno(efeito - FOREST + 1);
    else if (efeito == FEATHER_DUSTER) memset(f->fundo, 0, sizeof f->fundo);
    else if (efeito == SWORDS) f->presa = 4;
    else if (efeito == SPELLBINDING_CIRCLE || efeito == SHADOW_SPELL) enfraquecer(!q, efeito == SHADOW_SPELL ? 1000 : 500);
    else if (efeito == DARK_PIERCING_LIGHT || efeito == STOP_DEFENSE)
        for (i = 0; i < 5; i++) f->monstros[i].flags &= ~(HM_DOWN | (efeito == STOP_DEFENSE ? HM_DEFENSE : 0));
    else if (efeito == RAIGEKI || efeito == DARK_HOLE || efeito == CRUSH_CARD || tipo >= 0) {
        for (i = 0; i < 5; i++) if (f->monstros[i].id && (efeito == CRUSH_CARD ? f->monstros[i].attack >= 1500 : tipo < 0 || f->monstros[i].type == tipo))
            destruir(!q, i);
        if (efeito == DARK_HOLE) {
            memset(a->monstros, 0, sizeof a->monstros);
            memset(a->fundo, 0, sizeof a->fundo);
            memset(f->fundo, 0, sizeof f->fundo);
        }
    }
}

/* Um monstro que desceu à mostra faz o que faz ao chegar. */
static void chegar(int q, int id)
{
    int i;
    if (ao_descer[id].faz == 1 && ao_descer[id].todos) {
        for (i = 0; i < 5; i++) if (lados[!q].monstros[i].id && (ao_descer[id].tipo < 0 || lados[!q].monstros[i].type == ao_descer[id].tipo))
            destruir(!q, i);
    } else if (ao_descer[id].faz == 1 && (i = mais_forte(!q, ao_descer[id].tipo, 0)) >= 0) destruir(!q, i);
    if (ao_descer[id].faz == 2) enfraquecer(!q, ao_descer[id].menos);
}

/* A armadilha do lado q que para este ataque, a mais fraca que o consiga. O monstro que ataca cai, ou só não ataca. */
static int armadilha(int q, int i, int ataque)
{
    HmCard *melhor = NULL, *c;
    int id;
    for (c = lados[q].fundo; c < lados[q].fundo + 5; c++)
        if (c->type == ARMADILHA && limite(c->id) >= ataque && (!melhor || c->effect < melhor->effect)) melhor = c;
    if (!melhor) return 0;
    id = melhor->id;
    tirar(melhor);
    if (cartas[id].effect != FAKE_TRAP) {
        tirar(&lados[!q].monstros[i]);
        contas[q][DERRUBADOS]++;
        return 1;
    }
    contas[q][ATAQUES_PARADOS]++;
    if (devolve[id] == 1) ferir(!q, ataque);
    if (devolve[id] == 2) lados[q].vida = min(VIDA, lados[q].vida + ataque);
    return 1;
}

static void atacar(int q, int i, int alvo)
{
    HmCard *eu = &lados[q].monstros[i], *ele = &lados[!q].monstros[alvo];
    int j, tem = 0, meu, sobra, em_defesa, os_dois;
    eu->flags = HM_USED;
    for (j = 0; j < 5; j++) tem += lados[!q].monstros[j].id != 0;
    meu = ataque_de(q, i, tem ? alvo : -1);
    if (!eu->id || armadilha(!q, i, meu)) return;
    if (!tem) { ferir(!q, meu); return; }
    if (!ele->id) return;
    ele->flags &= ~HM_DOWN;
    em_defesa = ele->flags & HM_DEFENSE;
    os_dois = (cartas[eu->id].flags | cartas[ele->id].flags) & HM_DOOM;
    sobra = meu + Hm_StarBonus(eu->star, ele->star) - (em_defesa ? max(0, ele->defense) : ataque_de(!q, alvo, i));
    if (sobra < 0) ferir(q, -sobra);
    else if (!em_defesa) ferir(!q, sobra);
    if (os_dois) contas[!q][LEVADOS_JUNTO] += (cartas[ele->id].flags & HM_DOOM) != 0;
    if (os_dois || (em_defesa ? sobra > 0 : sobra >= 0)) tirar(ele);
    if (os_dois || (!em_defesa && sobra <= 0)) tirar(eu);
}

static int fazer_ritual(int q, int k)
{
    Lado *a = &lados[q];
    unsigned da_mao, da_mesa;
    const int feito = achar_ritual(a, a->fundo[k].id, &da_mao, &da_mesa);
    int i;
    if (!feito) return 0;
    for (i = 0; i < 5; i++) {
        if (da_mao >> i & 1) a->mao[i] = 0;
        if (da_mesa >> i & 1) tirar(&a->monstros[i]);
    }
    tirar(&a->fundo[k]);
    for (i = 0; a->monstros[i].id; i++) {
    }
    a->monstros[i] = em_campo(feito);
    contas[q][RITUAIS_FEITOS]++;
    chegar(q, feito);
    return 1;
}

/* --- o turno -------------------------------------------------------------- */

static void contar_mesa(const char *quando)
{
    int q, i;
    if (!narra) return;
    printf("    %s", quando);
    for (q = 0; q < 2; q++) {
        printf(" | %s %5d:", q ? "ele" : "eu ", lados[q].vida);
        for (i = 0; i < 5; i++) if (lados[q].monstros[i].id)
            printf(" %s %d%s%s", nomes[lados[q].monstros[i].id], ataque_de(q, i, -1), lados[q].monstros[i].flags & HM_DEFENSE ? "D" : "",
                   lados[q].monstros[i].flags & HM_DOWN ? "?" : "");
        for (i = 0; i < 5; i++) if (lados[q].fundo[i].id) printf(" [%s]", nomes[lados[q].fundo[i].id]);
    }
    puts("");
}

/* As cartas escolhidas saem da mão, na ordem. Uma de além da mão (Coração das Cartas) troca de lugar com uma que fica. */
static int tirar_da_mao(Lado *a, const unsigned char *escolha, int *ids)
{
    int lugar[5], usada[5] = {0}, n, i, k;
    for (n = 0; n < 5 && escolha[n]; n++) if ((lugar[n] = escolha[n] - 11) < 5) usada[lugar[n]] = 1;
    for (i = 0; i < n; i++) if (lugar[i] >= 5) {
        int *do_deck = &a->deck[a->compradas + lugar[i] - 5], troca;
        for (k = 0; k < 5 && usada[k]; k++) {
        }
        if (k == 5) return 0;
        troca = a->mao[k];
        a->mao[k] = *do_deck;
        *do_deck = troca;
        usada[k] = 1;
        lugar[i] = k;
    }
    for (i = 0; i < n; i++) ids[i] = a->mao[lugar[i]];
    for (i = 0; i < n; i++) a->mao[lugar[i]] = 0;
    return n;
}

static void jogar_da_mao(int q, const HmDecision *d)
{
    Lado *a = &lados[q];
    const int destino = d->selection[6], estrela2 = d->selection[7], virada = d->selection[8];
    int ids[5], n = tirar_da_mao(a, d->selection, ids), i, ataque = 0, defesa = 0, fundiu = 0;
    HmCard c;
    if (!n) return;
    if (destino >= 6 && destino <= 10) {
        if (virada) { a->fundo[destino - 6] = carta(ids[0]); a->fundo[destino - 6].flags = HM_DOWN; }
        else usar(q, ids[0], 0);
        return;
    }
    if (destino < 1 || destino > 5) return;
    if (cartas[ids[0]].type == EQUIPAMENTO) { usar(q, ids[0], destino); return; }
    c = a->monstros[destino - 1];
    i = !c.id;
    if (i) c = em_campo(ids[0]);
    for (; i < n; i++) {
        const int feita = c.id ? fusoes[c.id][ids[i]] : 0;
        if (cartas[ids[i]].type == EQUIPAMENTO && !feita) {
            ataque += equipa[ids[i]][c.id].ataque;
            defesa += equipa[ids[i]][c.id].defesa;
            continue;
        }
        fundiu |= feita != 0;
        c = em_campo(feita ? feita : ids[i]);                 /* sem fusão, a carta de cima fica no lugar da outra */
        ataque = defesa = 0;
    }
    contas[q][FUSOES] += fundiu;
    contas[q][NO_PRIMEIRO_TURNO] += fundiu && a->turnos == 1;
    equipar(&c, ataque, defesa, q);
    c.star = estrela2 ? carta(c.id).star2 : carta(c.id).star;
    c.flags = virada && n == 1 && !fundiu && !cacador[c.id].ataque && !ao_descer[c.id].faz ? HM_DOWN : 0;
    a->monstros[destino - 1] = c;
    if (!c.flags) chegar(q, c.id);
}

static void fase_da_mao(int q)
{
    Lado *a = &lados[q];
    const AiProfile *p = &a->perfil;
    const int no_deck = NO_DECK - a->compradas;
    HmOptions o = sabe(p);
    HmDecision d;
    AiTurn turno = {0};
    HmBoard b;
    int i;
    ver_mesa(&b, q);
    if (!q) {
        d = Hm_PlanHand(&b, &o, &regras);
        if (no_deck < 6 && d.selection[1]) {                  /* quem está sem deck não gasta duas cartas */
            o.materials = 1;
            d = Hm_PlanHand(&b, &o, &regras);
        }
    } else {                                                  /* this_turn, ai_brain.c */
        if (sorteio_da_ia(q, AI_ROLL_FUSE) < p->fuse) {
            turno.cards = no_deck < 10 ? 0 : no_deck < 20 ? 2 : o.materials;
            if (p->level == AI_LEVEL_FAIR && no_deck < 10 && no_deck > 1 && dominado(&b)) turno.cards = 2;
        }
        turno.cap = p->cap;
        if (sorteio_da_ia(q, AI_ROLL_DISTRACTED) < p->distracted) turno.slip = 1 + sorteio_da_ia(q, AI_ROLL_WHICH);
        turno.walls = p->skill >= AI_SKILL_FIELD;
        turno.traps = p->skill >= AI_SKILL_TRAPS;
        turno.clears = p->level == AI_LEVEL_FAIR;
        turno.tricks = truque(q);
        d = AiPlanner_Hand(&b, &o, &regras, &turno);
    }
    if (narra) {
        printf("%s, turno %d, com", q ? "ELE" : "EU", a->turnos);
        for (i = 0; i < 5; i++) printf("%s %s", i ? "," : "", nomes[a->mao[i]]);
        printf(": joga");
        for (i = 0; i < 5 && d.selection[i]; i++) printf("%s %s", i ? " +" : "", d.selection[i] <= 15 ? nomes[a->mao[d.selection[i] - 11]] : "(do deck)");
        puts("");
    }
    if (d.result == 1) jogar_da_mao(q, &d);
    else a->mao[0] = 0;
    contar_mesa("mão  ");
}

/* O roteiro do disco, a que o adversário deixa a mesa até saber planejá-la (AI_SKILL_FIELD): o ritual que puder, ataca o que
 * vence à vista, às vezes o que está virado, e defende o resto. */
static int roteiro(int q, const HmBoard *b)
{
    Lado *a = &lados[q];
    const HmDecision foge = AiPlanner_Retreat(b);
    int i, j;
    for (i = 0; i < 5; i++) if (a->fundo[i].type == RITUAL && fazer_ritual(q, i)) return 1;
    if (foge.result) {
        HmCard *c = &a->monstros[foge.selection[9] - 1];
        c->flags = (c->flags & HM_DOWN) | HM_DEFENSE | HM_USED;
        return 1;
    }
    for (i = 0; i < 5; i++) {
        const HmCard c = b->own[i];
        int alvo = -1, viradas = 0, tem = 0, as_cegas = 0;
        if (!c.id || c.flags & HM_USED) continue;
        for (j = 0; j < 5; j++) {
            const HmCard e = b->enemy[j];
            tem += e.id != 0;
            if (e.id < 0 && !sortear((unsigned)++viradas) && alvo < 0) { alvo = j; as_cegas = 1; }
            if (e.id > 0 && c.attack + Hm_StarBonus(c.star, e.star) > (e.flags & HM_DEFENSE ? e.defense : e.attack)) { alvo = j; as_cegas = 0; }
        }
        if (b->pinned) { a->monstros[i].flags |= HM_USED; return 1; }
        if (tem && as_cegas && sortear(8) >= 5) alvo = -1;
        if (!tem || alvo >= 0) atacar(q, i, max(0, alvo));
        else a->monstros[i].flags = (c.flags & HM_DOWN) | HM_USED | (stays(c.effect) ? c.flags & HM_DEFENSE : HM_DEFENSE);
        return 1;
    }
    return 0;
}

static int acabou(void) { return lados[0].vida <= 0 || lados[1].vida <= 0; }

static void fase_do_campo(int q, int sem_atacar)
{
    Lado *a = &lados[q];
    const HmOptions o = sabe(&a->perfil);
    const int engana = q && truque(q);
    int passo;
    for (passo = 0; passo < 24 && !acabou(); passo++) {
        HmBoard b;
        HmDecision d;
        ver_mesa(&b, q);
        b.pinned |= sem_atacar;
        if (q && a->perfil.skill < AI_SKILL_FIELD) {
            if (!roteiro(q, &b)) break;
            continue;
        }
        if (engana) {
            const int isca = AiPlanner_Lure(&b, &o, &regras);
            if (isca >= 0) b.own[isca].flags |= HM_USED;
        }
        d = Hm_PlanField(&b, &o, &regras, NULL);
        if (d.result != 2) break;
        if (d.selection[9] >= 6) {
            HmCard *c = &a->fundo[d.selection[9] - 6];
            const int id = c->id;
            if (c->type == ARMADILHA || (c->type == RITUAL && !fazer_ritual(q, d.selection[9] - 6))) c->flags |= HM_USED;
            else if (cartas[id].type != RITUAL) { tirar(c); usar(q, id, d.selection[10]); }
        } else if (d.selection[10] >= 56 && !b.pinned) atacar(q, d.selection[9] - 1, d.selection[10] - 56);
        else {
            HmCard *c = &a->monstros[d.selection[9] - 1];
            c->flags = (c->flags & HM_DOWN) | HM_USED | (d.selection[11] ? HM_DEFENSE : 0);
        }
    }
    contar_mesa("campo");
}

/* Quem vence: 0 ou 1, ou 2 se o duelo não acaba. */
static int duelar(int campo, int *turnos)
{
    int q, i;
    terreno = campo;
    semente = sortear(0xFFFFFFFFu);
    for (q = 0; q < 2; q++) {
        Lado *a = &lados[q];
        for (i = NO_DECK - 1; i > 0; i--) {
            const int j = (int)sortear((unsigned)i + 1), troca = a->deck[i];
            a->deck[i] = a->deck[j];
            a->deck[j] = troca;
        }
        a->vida = a->perfil.life[q] ? a->perfil.life[q] : VIDA;
    }
    for (*turnos = 0; *turnos < SEM_FIM; ++*turnos) {
        Lado *a = &lados[vez = *turnos & 1];
        int grande = 0;
        for (i = 0; i < 5; i++) if (!a->mao[i]) {
            if (a->compradas == NO_DECK) return !vez;         /* sem ter o que comprar, perde */
            a->mao[i] = a->deck[a->compradas++];
        }
        if (a->presa) a->presa--;
        a->turnos++;
        for (i = 0; i < 5; i++) {
            a->monstros[i].flags &= ~HM_USED;
            a->fundo[i].flags &= ~HM_USED;
        }
        fase_da_mao(vez);
        for (i = 0; i < 5; i++) grande |= a->monstros[i].id && ataque_de(vez, i, -1) >= 3000;
        contas[vez][TURNOS]++;
        contas[vez][TURNOS_COM_3000] += grande;
        fase_do_campo(vez, !*turnos);
        if (acabou()) return lados[0].vida > 0 ? 0 : 1;
    }
    return 2;
}

/* --- as tabelas ----------------------------------------------------------- */

static void ler_ritual(char *linha)
{
    Ritual r = {0};
    int id = 0, qual, aqui = 0, i;
    char como, *pede;
    if (sscanf(linha, "%d %d%n", &id, &r.resultado, &aqui) < 2) return;
    for (pede = strtok(linha + aqui, " \n"); pede && r.quantos < 5; pede = strtok(NULL, " \n")) {
        if (sscanf(pede, "%c%d", &como, &qual) != 2) continue;
        /* As que têm nome antes das que pedem um tipo: senão, um tipo gastaria a que tem nome. */
        for (i = r.quantos++; como == 'c' && i > 0 && r.como[i - 1] == 't'; i--) {
            r.como[i] = r.como[i - 1];
            r.qual[i] = r.qual[i - 1];
        }
        r.como[i] = como;
        r.qual[i] = qual;
    }
    rituais[id] = r;
}

static FILE *abrir(const char *nome)
{
    FILE *f = fopen(nome, "r");
    if (!f) { perror(nome); exit(1); }
    return f;
}

static char linha[1 << 16];

static void ler_tabelas(const char *arquivo)
{
    FILE *f = abrir(arquivo);
    while (fgets(linha, sizeof linha, f)) {
        int v[7] = {0};
        char nome[40];
        const int n = sscanf(linha + 1, "%d %d %d %d %d %d %d", &v[0], &v[1], &v[2], &v[3], &v[4], &v[5], &v[6]), id = v[0];
        if (n < 1 || id < 1 || id >= MAX_CARTAS) continue;
        switch (linha[0]) {
        case 'C':
            cartas[id] = (HmCard){.id = id, .type = v[1], .attack = v[2], .defense = v[3], .star = v[4], .star2 = v[5], .effect = v[6]};
            break;
        case 'N': if (sscanf(linha + 1, "%*d %39s", nome) == 1) memcpy(nomes[id], nome, sizeof nome); break;
        case 'F': fusoes[id][v[1]] = (unsigned short)v[2]; break;
        case 'E': equipa[id][v[1]].serve = 1; equipa[id][v[1]].ataque = (short)v[2]; equipa[id][v[1]].defesa = (short)v[3]; break;
        case 'M': cacador[id].tipo = v[1]; cacador[id].ataque = v[2]; break;
        case 'S': ao_descer[id].faz = v[1]; ao_descer[id].tipo = v[2]; ao_descer[id].todos = v[3]; ao_descer[id].menos = v[4]; break;
        case 'X': cartas[id].flags |= HM_DOOM; break;
        case 'P':
            magia_nova[id].tem = 1;
            magia_nova[id].sozinha = v[3];
            magia_nova[id].faz = (HmEffect){.action = (unsigned char)v[1], .target = HM_TARGET_OPPONENT, .which = (unsigned char)v[2]};
            break;
        case 'T': devolve[id] = v[1]; break;
        case 'R': ler_ritual(linha + 1); break;
        }
    }
    fclose(f);
}

static int meus[MAX_DECKS * NO_DECK];

/* Quantos decks há no arquivo; 0 se a conta das cartas não dá. */
static int ler_decks(const char *arquivo)
{
    FILE *f = abrir(arquivo);
    int id, quantas, n = 0;
    while (fscanf(f, "%d %d", &id, &quantas) == 2) while (quantas-- > 0 && n < MAX_DECKS * NO_DECK) meus[n++] = id;
    fclose(f);
    return n % NO_DECK ? 0 : n / NO_DECK;
}

/* As 40 cartas de um adversário, tiradas pelos pesos, no máximo três de cada, como no jogo. */
static void tirar_deck(const int *id, const int *peso, int n, int *deck)
{
    int tem[MAX_CARTAS] = {0}, total = 0, i, k = 0;
    for (i = 0; i < n; i++) total += peso[i];
    while (k < NO_DECK) {
        int resta = (int)sortear((unsigned)total);
        for (i = 0; resta >= peso[i]; i++) resta -= peso[i];
        if (tem[id[i]] < 3) { tem[id[i]]++; deck[k++] = id[i]; }
    }
}

typedef struct { int nivel, duelos, decks, campo, disco, jogador, habilidade, funde, truques, sorte; } Pedido;
static int *chave(Pedido *p, const char *nome, size_t n)
{
    static const char *const todas[] = {"campo", "disco", "jogador", "habilidade", "funde", "truques", "sorte", "narra"};
    int *const onde[] = {&p->campo, &p->disco, &p->jogador, &p->habilidade, &p->funde, &p->truques, &p->sorte, &narra};
    size_t i;
    for (i = 0; i < sizeof todas / sizeof *todas; i++) if (strlen(todas[i]) == n && !strncmp(todas[i], nome, n)) return onde[i];
    return NULL;
}

static void contra(const Pedido *p, int quem, const char *nome, char *deck, int campo)
{
    const int rival = quem < 0, numero = rival ? -quem : quem, posicao = AiLevels_Stage(numero) - (rival ? PASSO_DO_RIVAL : 0);
    static int id[MAX_CARTAS], peso[MAX_CARTAS];
    int n = 0, resultado[3] = {0}, i, q, turnos;
    long total = 0;
    char *carta_e_peso;
    for (carta_e_peso = strtok(deck, " \n"); carta_e_peso; carta_e_peso = strtok(NULL, " \n"))
        n += sscanf(carta_e_peso, "%d:%d", &id[n], &peso[n]) == 2;
    memset(contas, 0, sizeof contas);
    /* A mesma sorte para cada adversário e de uma vez para outra: dois decks se medem nos mesmos sorteios. */
    sorte = 88172645463325252ull + (unsigned)p->sorte * 2654435761ull;
    for (i = 0; i < p->duelos; i++) {
        const unsigned daqui = sortear(0xFFFFFFFFu);
        AiProfile *ele = &lados[1].perfil, *eu = &lados[0].perfil;
        memset(lados, 0, sizeof lados);
        AiLevels_Profile(ele, p->nivel, posicao, AiLevels_Peeks(numero), 0, 0, daqui);
        AiLevels_Profile(eu, AI_LEVEL_FAIR, 100, 0, 0, 0, daqui);
        eu->skill = p->jogador;
        eu->life[0] = ele->life[0];
        if (p->habilidade >= 0) ele->skill = p->habilidade;
        if (p->funde >= 0) ele->fuse = p->funde;
        if (p->truques >= 0) ele->tricks = p->truques;
        memcpy(lados[0].deck, meus + i % p->decks * NO_DECK, sizeof lados[0].deck);
        tirar_deck(id, peso, n, lados[1].deck);
        resultado[duelar(campo, &turnos)]++;
        total += turnos;
    }
    printf("%s\t%d\t%d\t%d\t%d\t%ld", nome, posicao, p->duelos, resultado[0], resultado[2], total);
    for (q = 1; q >= 0; q--) for (i = 0; i < CONTAS; i++) printf("\t%ld", contas[q][i]);
    puts("");
}

int main(int argc, char **argv)
{
    Pedido p = {.jogador = 100, .habilidade = -1, .funde = -1, .truques = -1};
    char *quais[128];
    int n = 0, i;
    FILE *f;
    if (argc < 5) { fputs("duelo TABELAS DECKS NIVEL DUELOS [chave=valor | adversário | adversário:campo]...\n", stderr); return 1; }
    for (i = 5; i < argc; i++) {
        char *igual = strchr(argv[i], '=');
        int *valor = igual ? chave(&p, argv[i], (size_t)(igual - argv[i])) : NULL;
        if (valor) *valor = atoi(igual + 1);
        else if (igual || n == 128) { fprintf(stderr, "não entendo %s\n", argv[i]); return 1; }
        else quais[n++] = argv[i];
    }
    p.nivel = atoi(argv[3]);
    p.duelos = atoi(argv[4]);
    ler_tabelas(argv[1]);
    if (!(p.decks = ler_decks(argv[2]))) { fprintf(stderr, "%s: cada deck tem %d cartas\n", argv[2], NO_DECK); return 1; }
    f = abrir(argv[1]);
    while (fgets(linha, sizeof linha, f)) {
        char de[16], nome[64];
        int quem, aqui, campo = p.campo;
        if (linha[0] != 'D' || sscanf(linha + 1, "%15s %d %*d %63s%n", de, &quem, nome, &aqui) != 3) continue;
        if (strcmp(de, p.disco ? "disco" : "nosso")) continue;
        for (i = 0; i < n; i++) {
            const size_t letras = strcspn(quais[i], ":");
            if (letras != strlen(nome) || strncmp(quais[i], nome, letras)) continue;
            if (quais[i][letras]) campo = atoi(quais[i] + letras + 1);
            break;
        }
        if (!n || i < n) contra(&p, quem, nome, linha + 1 + aqui, campo);
        fflush(stdout);
    }
    fclose(f);
    return 0;
}
