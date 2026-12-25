/* The tournament's new rounds (src/pc/free_duel/rivals.h), with the mod the
 * port ships them in (mods/grande-torneio): every rival's entry is read, its
 * text goes through the listing compiler the game uses, and the campaign is
 * walked round by round, winning and losing. */
#include "pc/free_duel/dialog_faces.h"
#include "pc/free_duel/duelists.h"
#include "pc/free_duel/rivals.h"
#include "pc/free_duel/story.h"
#include "pc/debug/log.h"
#include "pc/mods/json.h"
#include "pc/text/listing.h"
#include "pc/text/text.h"
#include "types.h"
#include <assert.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define MODE_CAMPAIGN 2
#define MODE_FREE_DUEL 6
#define MODE_GAME_OVER 12

u8 gMain_bActiveModeState, gMain_bReturnMode, gDuel_bPostDuelMainMode, gDuel_bPlayerLost;
s8 gDuel_bOpponentID;
u16 gDuel_awPlayerDeck[0x600];

/* --- what the module leans on --- */
static int notes;
void Mods_Note(const char *mod, const char *format, ...)
{
    va_list values;
    va_start(values, format);
    fprintf(stderr, "%s: ", mod);
    vfprintf(stderr, format, values);
    fputc('\n', stderr);
    va_end(values);
    notes++;
}
int Log_Wanted(LogChannel channel) { (void)channel; return 0; }
void Log_Printf(LogChannel channel, const char *format, ...) { (void)channel; (void)format; }
int Tables_FreeDuelRecordCap(void) { return 999; }
static int scene_had_it;
int Story_HadDuel(void) { return scene_had_it; }
static int story;
static unsigned char flags[0x800];
#define STORY_OVER 0x706                /* Nitemare is in Free Duel */
s32 Campaign_TestStoryFlag(s32 flag) { return flag == story || flags[flag]; }
void Library_UpdateCardUsedFlag(s32 flag) { flags[flag] = 1; }
static const char *language = "pt";
int Language_Current(void) { return 6; }
const char *Language_Code(int which) { (void)which; return language; }

static const char *const opponents[] = {
    "Rex Raptor", "Weevil Underwood", "Mai Valentine", "Bandit Keith", "Shadi", "Yami Bakura", "Pegasus", "Isis",
    "Kaiba"};
static const char *const keys[] = {"mokuba", "tea", "bonz", "mako", "espa-roba", "panik", "para-e-dox", "arkana",
                                   "joey"};
#define ROUNDS 9
static const int intros[ROUNDS] = {0x54B, 0x54E, 0x551, 0x554, 0x557, 0x55D, 0x560, 0x563, 0x566};
static const int shops[ROUNDS] = {0x54A, 0x56C, 0x56D, 0x56E, 0x56F, 0x570, 0x571, 0x572, 0x573};
static char names[ROUNDS][40];
static unsigned short records[128][2];
static unsigned char portrait[48 * 48 + 128];

int Duelists_Named(const char *text)
{
    int i;
    for (i = 0; i < ROUNDS; i++) {
        if (!strcmp(text, opponents[i])) return 9 + i;
    }
    return !strcmp(text, "Simon Muran") ? 1 : -1;
}
const char *Duelists_Name(int duelist) { return names[duelist - 40]; }
const unsigned char *Duelists_Portrait(int duelist) { (void)duelist; return portrait; }
unsigned short *Duelists_RecordSlot(void *state, int duelist)
{
    assert(state == gDuel_awPlayerDeck);
    return records[duelist];
}

int TextEntries_PageLetters(int channel) { return channel == 0 ? 279 : 219; }
static int encode(uint32_t character)
{
    if (character == ' ') return 0;
    if (character < 0x7F) return (int)(character - ' ');
    return character < 0x500 ? (int)character : -1;
}
static void report(void *context, int line, const char *message)
{
    (void)context;
    fprintf(stderr, "line %d: %s\n", line, message);
    notes++;
}
/* Kept while the test runs, as the game keeps its own: the rivals' texts point into them. */
static TextUnit **texts;
static int text_count;
static TextUnit *keep_text(TextUnit *unit)
{
    TextUnit **more = unit ? realloc(texts, (size_t)(text_count + 1) * sizeof(*texts)) : NULL;
    if (!unit) return NULL;
    assert(more);
    texts = more;
    texts[text_count++] = unit;
    return unit;
}
static void free_texts(void)
{
    while (text_count) TextListing_Free(texts[--text_count]);
    free(texts);
}
const unsigned char *Text_CompileOwn(const char *listing, int id, size_t *size)
{
    static const uint32_t bases[TEXT_BANK_COUNT] = {0x801B0000u, 0x801C0000u, 0x801D0000u};
    TextUnit *unit = keep_text(TextListing_Compile(listing, strlen(listing), bases, NULL, 0, encode, report, NULL));
    int i;
    assert(unit);
    for (i = 0; i < unit->string_count; i++) {
        if (unit->strings[i].id == id) {
            *size = unit->size - unit->strings[i].offset;
            return unit->data + unit->strings[i].offset;
        }
    }
    return NULL;
}

/* --- the cases --- */
static void read_mod(const char *folder)
{
    int i;
    for (i = 0; i < ROUNDS; i++) {
        char path[1024], error[200];
        JsonDocument *file;
        const JsonValue *campaign;
        snprintf(path, sizeof path, "%s/duelists/%s.json", folder, keys[i]);
        file = Json_ParseFile(path, error, sizeof error);
        if (!file) {
            fprintf(stderr, "%s: %s\n", path, error);
            exit(1);
        }
        snprintf(names[i], sizeof names[i], "%s", Json_String(Json_Member(Json_Root(file), "name"), "?"));
        campaign = Json_Member(Json_Root(file), "campaign");
        assert(!strcmp(Json_String(Json_Member(campaign, "before"), ""), opponents[i]));
        assert(Rivals_Read("grande-torneio", campaign, keys[i]) == i);
        Rivals_Place(i, 40 + i);
        Json_Free(file);
    }
    Rivals_BuildText();
}

/* How many times the text from `at` to `end` has {fx code how}. */
static int shows(const unsigned char *at, const unsigned char *end, int code, int how)
{
    int times = 0;
    for (; at + 2 < end; at++) times += at[0] == 0xF6 && at[1] == code && at[2] == how;
    return times;
}

static void walk(void)
{
    static const unsigned char disc[] = {0xFF};
    int i;
    memset(records, 0, sizeof records);
    memset(flags, 0, sizeof flags);
    for (i = 0; i < ROUNDS; i++) {
        const unsigned char *text, *at;
        /* The shop, before the rival: the disc's own words. */
        assert(Rivals_Text(shops[i], disc) == disc);
        /* The round opens with the rival. */
        text = Rivals_Text(intros[i], disc);
        assert(text && text != disc);
        for (at = text; !(at[0] == 0xF8 && at[1] == 0x0D); at++) assert(at < text + 1000);
        /* Back to the shop it came from, in no scene of a mod's (story.h). */
        assert(at[2] == 40 + i && at[3] == STORY_BACK_TO_SHOP && at[4] == 0 && at[5] == 0);
        assert(at[6] == (i < 4 ? 0xD0 : 0xE0) && at[7] == 0x71 && at[8] == 0xFF);
        /* Its own portrait comes and goes; Téa and Joey are the campaign's own characters. */
        assert(shows(text, at, DIALOG_FACE_OF(40 + i), 0x00) == (i != 1 && i != 8));
        assert(shows(text, at, DIALOG_FACE_OF(40 + i), 0x80) == (i != 1 && i != 8));
        assert(Rivals_StandsFor(40 + i) == 9 + i);
        assert(!Rivals_Met(i, records[40 + i][0]));
        gDuel_bOpponentID = (s8)(40 + i);
        gDuel_bPostDuelMainMode = MODE_CAMPAIGN;
        gMain_bActiveModeState = MODE_CAMPAIGN;
        gDuel_bPlayerLost = 1;
        /* A duel against it in a mod's scene is that scene's to count. */
        scene_had_it = 1;
        Rivals_AfterDuel();
        assert(gMain_bActiveModeState == MODE_CAMPAIGN && !records[40 + i][1]);
        scene_had_it = 0;
        /* Lost: a game over, and the round still opens with the rival. */
        Rivals_AfterDuel();
        assert(gMain_bActiveModeState == MODE_GAME_OVER && gMain_bReturnMode == MODE_GAME_OVER);
        assert(records[40 + i][0] == 0 && records[40 + i][1] == 1);
        assert(Rivals_Text(intros[i], disc) == text);
        /* Won: back to the shop, whose keeper knows, and then the disc's. */
        gMain_bActiveModeState = MODE_CAMPAIGN;
        gDuel_bPlayerLost = 0;
        Rivals_AfterDuel();
        assert(gMain_bActiveModeState == MODE_CAMPAIGN && records[40 + i][0] == 1);
        assert(flags[0xD0 + i] && !flags[0xD1 + i]);    /* the flag of its own, for the story's scenes */
        assert(Rivals_Text(shops[i], disc) != disc);
        assert(Rivals_Text(intros[i], disc) == disc);
        assert(Rivals_Met(i, records[40 + i][0]));
        /* The record alone will do (a save from before the flag) until the
         * story ends; from there on the rival stands there again. */
        flags[0xD0 + i] = 0;
        assert(Rivals_Text(intros[i], disc) == disc);
        flags[STORY_OVER] = 1;
        assert(Rivals_Text(intros[i], disc) != disc);
        flags[STORY_OVER] = 0;
        flags[0xD0 + i] = 1;
        /* A Free Duel against it is the Free Duel screen's to count. */
        gDuel_bPostDuelMainMode = MODE_FREE_DUEL;
        gMain_bActiveModeState = MODE_FREE_DUEL;
        gDuel_bPlayerLost = 1;
        Rivals_AfterDuel();
        assert(gMain_bActiveModeState == MODE_FREE_DUEL && records[40 + i][0] == 1);
    }
    /* The disc's own opponents and every other text are left alone. */
    gDuel_bOpponentID = 9;
    gDuel_bPostDuelMainMode = gMain_bActiveModeState = MODE_CAMPAIGN;
    Rivals_AfterDuel();
    assert(gMain_bActiveModeState == MODE_CAMPAIGN);
    assert(Rivals_StandsFor(9) == 9 && Rivals_StandsFor(100) == 100);
    assert(Rivals_Text(0x54C, disc) == disc);
}

int main(int argc, char **argv)
{
    const char *folder = argc > 1 ? argv[1] : "mods/grande-torneio";
    static const char *const languages[] = {"pt", "en-us", "fr"};
    static const char *const bad[] = {
        "{\"before\": \"Simon Muran\"}", "{\"before\": \"Nobody\"}", "{}", "[]",
    };
    size_t i;
    for (i = 0; i < sizeof languages / sizeof languages[0]; i++) {
        language = languages[i];
        read_mod(folder);
        assert(!notes);
        walk();
        Rivals_Clear();
    }
    /* A save past a round shows its rival in Free Duel, beaten or not. */
    read_mod(folder);
    story = 0x6E0 + 9;
    assert(Rivals_Met(0, 0) && !Rivals_Met(1, 0));
    Rivals_Clear();
    assert(Rivals_Text(0x54B, NULL) == NULL && Rivals_StandsFor(40) == 40);
    for (i = 0; i < sizeof bad / sizeof bad[0]; i++) {
        char error[200];
        JsonDocument *one = Json_Parse(bad[i], error, sizeof error);
        notes = 0;
        assert(one && Rivals_Read("test", Json_Root(one), "duelists[0]") == -1 && notes == 1);
        Json_Free(one);
    }
    free_texts();
    puts("rivals: ok");
    return 0;
}
