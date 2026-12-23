/* More rounds for the KaibaCorp tournament (rivals.h, notes/torneio.md). */
#include "rivals.h"
#include "duelists.h"
#include "game/campaign_flags.h"
#include "pc/cards/tables.h"
#include "pc/debug/log.h"
#include "pc/mods/json.h"
#include "pc/mods/mods.h"
#include "pc/text/by_language.h"
#include "pc/text/text.h"
#include "types.h"
#include "psyq/libgte.h"
#include "psyq/libgpu.h"
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* The rounds, by the opponent the disc has in each: the string the card shop
 * greets with before it (the first shop has two ids for one text), the string
 * the round opens with, and the low byte of the songs of the arena and of
 * the duel, which the preliminaries, the finals and the last duel each have
 * their own of ({f8 0E} and {f8 0D}'s last operand in those strings). */
static const struct {
    unsigned char opponent;
    unsigned short shop, other_shop, intro;
    unsigned char arena_song, duel_song;
} rounds[] = {
    {0x09, 0x054A, 0x056B, 0x054B, 0x60, 0xD0}, {0x0A, 0x056C, 0x056C, 0x054E, 0x60, 0xD0},
    {0x0B, 0x056D, 0x056D, 0x0551, 0x60, 0xD0}, {0x0C, 0x056E, 0x056E, 0x0554, 0x60, 0xD0},
    {0x0D, 0x056F, 0x056F, 0x0557, 0x70, 0xE0}, {0x0E, 0x0570, 0x0570, 0x055D, 0x70, 0xE0},
    {0x0F, 0x0571, 0x0571, 0x0560, 0x70, 0xE0}, {0x10, 0x0572, 0x0572, 0x0563, 0x70, 0xE0},
    {0x11, 0x0573, 0x0573, 0x0566, 0x70, 0xE0},
};
#define ROUND_COUNT ((int)(sizeof rounds / sizeof rounds[0]))

#define RIVALS_MAX 40
#define PAGES_MAX 1500                  /* a text's pages, as a listing */
#define CHARACTER_MAX 0x40              /* {fx 01}-{fx 40}: the campaign's large characters */
#define STORY_DUELIST_SHOWN 0x6E0       /* + a duelist: Free Duel shows it (Text_UnlockDuelist) */
#define STORY_OVER (STORY_DUELIST_SHOWN + 38)   /* Nitemare, the story's last; the credits keep it */

/* A rival's portrait goes over one of the 25 the scene's package puts in VRAM
 * (notes/dialog-portrait-bank.md), which is uploaded again with every scene:
 * {fx 4E}, a guard of the palace, who is in one scene of the first part. */
#define PORTRAIT_CODE 0x4E
#define PORTRAIT_SLOT (PORTRAIT_CODE - 0x41)
#define PORTRAIT_IMAGE_BYTES (48 * 48)

typedef struct {
    int round;                         /* into rounds */
    int duelist;                       /* its id this run, -1 without one */
    int character;                     /* {fx}'s, 0 for its portrait */
    int flag;                          /* the story's, set by a win; 0 for the record */
    char *title, *intro, *won;         /* in this launch's language, as a listing's text; NULL none */
    const unsigned char *intro_text, *won_text;
    size_t intro_size;
} Rival;

static Rival rivals[RIVALS_MAX];
static int rival_count;

/* The game's own, by the types and numbers its headers give them
 * (script_scene.h, main_modes.h, main_mode_state.h, duel_session_controls.h,
 * save_data.h), which only the game's units can include. */
#define MODE_CAMPAIGN 2
#define MODE_GAME_OVER 12
extern u8 gMain_bActiveModeState, gMain_bReturnMode, gDuel_bPostDuelMainMode, gDuel_bPlayerLost;
extern s8 gDuel_bOpponentID;
extern u16 gScript_SavePromptSceneOperand;
extern u16 gDuel_awPlayerDeck[];       /* the running save's start (SaveDataState) */

/* --- a duelist entry's "campaign" ----------------------------------------- */

/* One text for this launch's language: a list of pages (or one string) for
 * every language, or an object of those by language. Joined by {page}. */
static char *read_pages(const char *mod, const char *where, const JsonValue *campaign, const char *name)
{
    const JsonValue *value = ByLanguage(Json_Member(campaign, name)), *page;
    char *text;
    size_t used = 0;
    if (!value) return NULL;
    if (!(text = malloc(PAGES_MAX))) return NULL;
    text[0] = '\0';
    page = Json_TypeOf(value) == JSON_ARRAY ? Json_At(value, 0) : value;
    while (page) {
        const char *words = Json_String(page, NULL);
        int wrote = words ? snprintf(text + used, PAGES_MAX - used, "%s%s", used ? "{page}" : "", words) : -1;
        if (wrote < 0 || (size_t)wrote >= PAGES_MAX - used) {
            Mods_Note(mod, "%s: campaign \"%s\" is a list of pages of text, up to %d letters in all", where, name,
                      PAGES_MAX);
            free(text);
            return NULL;
        }
        used += (size_t)wrote;
        page = Json_TypeOf(value) == JSON_ARRAY ? Json_Next(page) : NULL;
    }
    if (!used) {
        free(text);
        return NULL;
    }
    return text;
}

int Rivals_Read(const char *mod, const JsonValue *value, const char *where)
{
    const char *before = Json_String(Json_Member(value, "before"), NULL);
    const int opponent = before ? Duelists_Named(before) : -1;
    const long character = Json_Number(Json_Member(value, "character"), 0);
    const long flag = Json_Number(Json_Member(value, "flag"), 0);
    Rival *rival;
    int round;
    if (Json_TypeOf(value) != JSON_OBJECT) {
        Mods_Note(mod, "%s: campaign is an object with \"before\" and its texts", where);
        return -1;
    }
    for (round = 0; round < ROUND_COUNT && rounds[round].opponent != opponent; round++) {
    }
    if (round == ROUND_COUNT) {
        Mods_Note(mod, "%s: campaign's \"before\" is an opponent of the tournament, Rex Raptor to Kaiba", where);
        return -1;
    }
    if (rival_count == RIVALS_MAX) {
        Mods_Note(mod, "%s: the tournament holds %d more duelists", where, RIVALS_MAX);
        return -1;
    }
    rival = &rivals[rival_count];
    memset(rival, 0, sizeof *rival);
    rival->round = round;
    rival->duelist = -1;
    if (character >= 1 && character <= CHARACTER_MAX) rival->character = (int)character;
    else if (character) Mods_Note(mod, "%s: campaign's \"character\" is 1 to %d", where, CHARACTER_MAX);
    if (flag > 0 && flag <= CAMPAIGN_FLAG_ID_MASK) rival->flag = (int)flag;
    else if (flag) Mods_Note(mod, "%s: campaign's \"flag\" is a story flag, 0x1 to 0x%X", where, CAMPAIGN_FLAG_ID_MASK);
    rival->title = read_pages(mod, where, value, "title");
    rival->intro = read_pages(mod, where, value, "intro");
    rival->won = read_pages(mod, where, value, "won");
    return rival_count++;
}

void Rivals_Place(int rival, int duelist)
{
    if (rival >= 0 && rival < rival_count) rivals[rival].duelist = duelist;
}

void Rivals_Clear(void)
{
    int i;
    for (i = 0; i < rival_count; i++) {
        free(rivals[i].title);
        free(rivals[i].intro);
        free(rivals[i].won);
    }
    memset(rivals, 0, sizeof rivals);
    rival_count = 0;
}

int Rivals_Met(int rival, int wins)
{
    if (rival < 0 || rival >= rival_count) return 0;
    return wins > 0 || Campaign_TestStoryFlag(STORY_DUELIST_SHOWN + rounds[rivals[rival].round].opponent) != 0;
}

/* --- the texts ------------------------------------------------------------ */

static const unsigned char *compile(const Rival *rival, int id, size_t *size, const char *format, ...)
{
    static char listing[PAGES_MAX * 2];
    const unsigned char *text;
    va_list values;
    int wrote;
    va_start(values, format);
    wrote = vsnprintf(listing, sizeof listing, format, values);
    va_end(values);
    if (wrote < 0 || (size_t)wrote >= sizeof listing) return NULL;
    text = Text_CompileOwn(listing, id, size);
    if (!text) LOG(LOG_MODS, "rivals: a text of %s did not compile", Duelists_Name(rival->duelist));
    return text;
}

/* The round's opening as the disc writes its own ([054E]): the shop fades
 * out, the arena in, the announcer calls the match, and the opponent talks
 * and duels. The scene after a win is written in when it is known
 * (Rivals_Text); a loss does not reach its scene (Rivals_AfterDuel). */
static void build_intro(Rival *rival)
{
    char shown[16] = "", hidden[16] = "";
    if (rival->character) {
        snprintf(shown, sizeof shown, "{fx %02X 00}", rival->character);
    } else if (Duelists_Portrait(rival->duelist)) {
        snprintf(shown, sizeof shown, "{fx %02X 00}", PORTRAIT_CODE);
        snprintf(hidden, sizeof hidden, "{fx %02X 80}", PORTRAIT_CODE);
    }
    rival->intro_text = compile(
        rival, TEXT_OWN_RIVAL_INTRO, &rival->intro_size,
        "@bank dialog\n\n[%04X]\n"
        "{f8 15 A1}{f8 11 83}{fx 16 82}{f8 0E %02X 70}{state 05 09 00}{fx 54 00}%s\nYugi vs %s!{page}{fx 54 80}"
        "%s%s{page}%s{f8 11 00}{f8 0D %02X 00 00 00 %02X 71}{end}\n",
        TEXT_OWN_RIVAL_INTRO, rounds[rival->round].arena_song, rival->title ? rival->title : "Extra Match!",
        Duelists_Name(rival->duelist), shown, rival->intro ? rival->intro : "...", hidden, (unsigned)rival->duelist,
        rounds[rival->round].duel_song);
}

void Rivals_BuildText(void)
{
    int i;
    for (i = 0; i < rival_count; i++) {
        Rival *rival = &rivals[i];
        size_t size;
        if (rival->duelist < 0 || rival->intro_text) continue;
        build_intro(rival);
        if (rival->won)
            rival->won_text = compile(rival, TEXT_OWN_RIVAL_WON, &size, "@bank dialog\n\n[%04X]\n%s{end}\n",
                                      TEXT_OWN_RIVAL_WON, rival->won);
    }
    if (rival_count) LOG(LOG_MODS, "rivals: %d more rounds in the tournament", rival_count);
}

static int beaten(const Rival *rival)
{
    if (rival->flag) {
        if (Campaign_TestStoryFlag(rival->flag)) return 1;
        /* Told by the record in a story never finished: a save from before the
         * rival had a flag has nothing else. */
        if (Campaign_TestStoryFlag(STORY_OVER)) return 0;
    }
    return Duelists_RecordSlot(gDuel_awPlayerDeck, rival->duelist)[0] > 0;
}

/* The round's first rival the save has not beaten, and the last it has. */
static Rival *next_of(int round)
{
    int i;
    for (i = 0; i < rival_count; i++) {
        if (rivals[i].round == round && rivals[i].intro_text && !beaten(&rivals[i])) return &rivals[i];
    }
    return NULL;
}

static const Rival *last_of(int round)
{
    int i;
    for (i = rival_count - 1; i >= 0; i--) {
        if (rivals[i].round == round && rivals[i].won_text && beaten(&rivals[i])) return &rivals[i];
    }
    return NULL;
}

/* {f8 0D}'s operands end the text, before {end}: the opponent, the scene
 * after a win, the one after a loss, the field and the song. */
static void set_scene(Rival *rival, int scene)
{
    unsigned char *end = (unsigned char *)rival->intro_text + rival->intro_size;
    size_t back;
    for (back = 9; back <= rival->intro_size && back < 24; back++) {
        unsigned char *at = end - back;
        if (at[0] == 0xF8 && at[1] == 0x0D && at[2] == rival->duelist) {
            at[3] = (unsigned char)scene;
            return;
        }
    }
}

static void upload_portrait(const Rival *rival)
{
    const unsigned char *record = rival->character ? NULL : Duelists_Portrait(rival->duelist);
    RECT rect;
    if (!record) return;
    rect.x = 0x380 + PORTRAIT_SLOT % 5 * 24;
    rect.y = PORTRAIT_SLOT / 5 * 48;
    rect.w = 24;
    rect.h = 48;
    LoadImage(&rect, (u32 *)record);
    rect.x = 0x380 + PORTRAIT_SLOT / 16 * 64;
    rect.y = 0xF0 + PORTRAIT_SLOT % 16;
    rect.w = 64;
    rect.h = 1;
    LoadImage(&rect, (u32 *)(record + PORTRAIT_IMAGE_BYTES));
}

const unsigned char *Rivals_Text(int id, const unsigned char *text)
{
    int round;
    if (!rival_count) return text;
    for (round = 0; round < ROUND_COUNT; round++) {
        if (id == rounds[round].intro) {
            Rival *rival = next_of(round);
            if (!rival) return text;
            /* Back to the shop after a win: the scene its menu saves and
             * Build Deck returns to (Script_OpSavePrompt), which comes
             * right before this text in the scene. */
            set_scene(rival, (u8)gScript_SavePromptSceneOperand);
            upload_portrait(rival);
            return rival->intro_text;
        }
        if (id == rounds[round].shop || id == rounds[round].other_shop) {
            const Rival *rival = last_of(round);
            return rival ? rival->won_text : text;
        }
    }
    return text;
}

/* --- the duel -------------------------------------------------------------- */

static const Rival *rival_at(int duelist)
{
    int i;
    for (i = 0; i < rival_count; i++) {
        if (rivals[i].duelist == duelist && duelist >= DUELISTS_RETAIL_COUNT) return &rivals[i];
    }
    return NULL;
}

int Rivals_StandsFor(int duelist)
{
    const Rival *rival = rival_at(duelist);
    return rival ? rounds[rival->round].opponent : duelist;
}

void Rivals_AfterDuel(void)
{
    const Rival *rival = rival_at(gDuel_bOpponentID);
    unsigned short *record;
    if (!rival || gDuel_bPostDuelMainMode != MODE_CAMPAIGN) return;
    record = Duelists_RecordSlot(gDuel_awPlayerDeck, rival->duelist);
    /* The Free Duel screen counts its own duels; the campaign counts none,
     * and this one is what says the round is over. */
    record += gDuel_bPlayerLost != 0;
    if (*record < Tables_FreeDuelRecordCap()) ++*record;
    if (!gDuel_bPlayerLost) {
        if (rival->flag) Library_UpdateCardUsedFlag(rival->flag);
        return;
    }
    gMain_bActiveModeState = MODE_GAME_OVER;
    gMain_bReturnMode = MODE_GAME_OVER;
}
