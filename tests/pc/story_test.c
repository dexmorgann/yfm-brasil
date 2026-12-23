/* Scenes a mod adds to the campaign (src/pc/free_duel/story.h): a mod of the
 * test's own for every rule of a scene, and the one the port ships
 * (mods/grande-torneio), whose scenes must all be read and compiled, in both
 * its languages, with no complaint. */
#ifdef NDEBUG
#undef NDEBUG
#endif
#include "pc/free_duel/duelists.h"
#include "pc/free_duel/story.h"
#include "pc/debug/log.h"
#include "pc/mods/json.h"
#include "pc/mods/mods.h"
#include "pc/text/listing.h"
#include "pc/text/text.h"
#include "types.h"
#include "psyq/libgte.h"
#include "psyq/libgpu.h"
#include <assert.h>
#include <dirent.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#ifndef _WIN32
#include <unistd.h>
#endif
#include "pc/compat/fs.h"

#define MODE_CAMPAIGN 2
#define MODE_FREE_DUEL 6
#define MODE_GAME_OVER 12
#define FIRST_ADDED 40

u8 gMain_bActiveModeState, gMain_bReturnMode, gDuel_bPostDuelMainMode, gDuel_bPlayerLost, gCampaignSceneIndex;
s8 gDuel_bOpponentID;
u16 gScript_SavePromptSceneOperand;
u16 gDuel_awPlayerDeck[0x600];

/* --- what the module leans on --- */
static int notes, quiet;
void Mods_Note(const char *mod, const char *format, ...)
{
    va_list values;
    notes++;
    if (quiet) return;
    va_start(values, format);
    fprintf(stderr, "%s: ", mod);
    vfprintf(stderr, format, values);
    fputc('\n', stderr);
    va_end(values);
}
static const char *mod_id, *mod_directory;
int Mods_LoadedCount(void) { return 1; }
int Mods_Loaded(int at) { return at; }
int Mods_Active(int mod) { (void)mod; return 1; }
const char *Mods_Id(int mod) { (void)mod; return mod_id; }
const char *Mods_Directory(int mod) { (void)mod; return mod_directory; }
static const char *off = "off";         /* the one setting that is */
int Mods_EntryUsed(const char *id, const JsonValue *entry, const char *where)
{
    (void)id, (void)where;
    return strcmp(Json_String(Json_Member(entry, "setting"), ""), off) != 0;
}
static const char *user_dir;
const char *Paths_UserDir(void) { return user_dir; }
static char told_last[64];      /* the id of the last scene the module said it told */
int Log_Wanted(LogChannel channel) { return channel == LOG_MODS; }
void Log_Printf(LogChannel channel, const char *format, ...)
{
    va_list values;
    (void)channel;
    if (strcmp(format, "story: %s")) return;
    va_start(values, format);
    vsnprintf(told_last, sizeof told_last, "%s", values);
    va_end(values);
}
int Tables_FreeDuelRecordCap(void) { return 2; }
static const char *language = "pt";
int Language_Current(void) { return 0; }
const char *Language_Code(int which) { (void)which; return language; }

static unsigned char flags[0x800];
s32 Campaign_TestStoryFlag(s32 flag) { assert(flag > 0 && flag < 0x800); return flags[flag]; }
void Library_UpdateCardUsedFlag(s32 flag) { assert(flag > 0 && flag < 0x800); flags[flag] = 1; }

/* The mod's duelists, by the names of its files, in no order that matters. */
static char keys[88][64];
static int key_count;
static unsigned short records[128][2];
int Duelists_Find(const char *identity)
{
    const char *key = strchr(identity, ':');
    int i;
    assert(key);
    for (i = 0; i < key_count; i++) {
        if (!strcmp(key + 1, keys[i])) return FIRST_ADDED + i;
    }
    return -1;
}
int Duelists_Named(const char *text)
{
    return !strcmp(text, "Simon Muran") ? 1 : !strcmp(text, "Kaiba") ? 17 : -1;
}
unsigned short *Duelists_RecordSlot(void *state, int duelist)
{
    assert(state == gDuel_awPlayerDeck);
    return records[duelist];
}
static unsigned char portraits[128][48 * 48 + 128];
const unsigned char *Duelists_Portrait(int duelist) { return portraits[duelist]; }

static RECT uploads[16];
static const void *uploaded[16];
static int upload_count;
int LoadImage(RECT *rect, u32 *pixels)
{
    assert(upload_count < 16);
    uploaded[upload_count] = pixels;
    uploads[upload_count++] = *rect;
    return 0;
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
    if (!quiet) fprintf(stderr, "line %d: %s\n", line, message);
    notes++;
}
static size_t last_size;
const unsigned char *Text_CompileOwn(const char *listing, int id, size_t *size)
{
    static const uint32_t bases[TEXT_BANK_COUNT] = {0x801B0000u, 0x801C0000u, 0x801D0000u};
    TextUnit *unit = TextListing_Compile(listing, strlen(listing), bases, NULL, 0, encode, report, NULL);
    int i;
    if (!unit) return NULL;
    for (i = 0; i < unit->string_count; i++) {
        if (unit->strings[i].id == id) {
            *size = last_size = unit->size - unit->strings[i].offset;
            return unit->data + unit->strings[i].offset;
        }
    }
    return NULL;
}

/* --- a mod of the test's own --- */
#define FOLDER "story_test_mod"
static void put_file(const char *name, const char *text)
{
    char path[256];
    FILE *file;
    mkdir(FOLDER, 0777);
    mkdir(FOLDER "/story", 0777);
    snprintf(path, sizeof path, FOLDER "/story/%s", name);
    file = fopen(path, "wb");
    assert(file);
    fputs(text, file);
    fclose(file);
}
static void drop_files(void)
{
    remove(FOLDER "/story/scenes.json");
    remove(FOLDER "/story/text-pt.txt");
    remove(FOLDER "/story/text-en.txt");
    rmdir(FOLDER "/story");
    rmdir(FOLDER);
}
static void build(const char *scenes, const char *texts)
{
    put_file("scenes.json", scenes);
    put_file("text-pt.txt", texts);
    mod_id = "test";
    mod_directory = FOLDER;
    snprintf(keys[0], sizeof keys[0], "mana");
    snprintf(keys[1], sizeof keys[1], "mahad");
    key_count = 2;
    notes = 0;
    Story_Clear();
    Story_Build();
    memset(flags, 0, sizeof flags);
    memset(records, 0, sizeof records);
    upload_count = 0;
    gMain_bActiveModeState = 0x40 | MODE_CAMPAIGN;
}

/* The two bytes at `at`, wherever they are in a scene's text. */
static const unsigned char *find(const unsigned char *text, int a, int b)
{
    size_t i;
    for (i = 0; i + 1 < 0x4000; i++) {
        if (text[i] == a && text[i + 1] == b) return text + i;
    }
    assert(!"not in the text");
    return NULL;
}

static const unsigned char disc[] = {0xFF};

static void when_they_are_told(void)
{
    const unsigned char *first, *text;
    int instead;
    build("{\"scenes\": ["
          "{\"id\": \"one\", \"before\": \"0x051F\", \"if\": \"0x23\", \"unless\": [\"0x26\", 39], \"once\": \"0x70\"},"
          "{\"id\": \"two\", \"before\": [\"0x051F\", \"0x0520\"], \"beat\": \"Simon Muran\", \"not_beat\": \"mana\"},"
          "{\"id\": \"unwanted\", \"before\": \"0x0601\", \"instead\": true, \"setting\": \"off\"},"
          "{\"id\": \"place\", \"before\": \"0x0601\", \"instead\": true, \"setting\": \"on\"},"
          "{\"id\": \"night\", \"at_flag\": \"0x6E\", \"instead\": true},"
          "{\"id\": \"last\", \"follows\": \"0x05D6\", \"once\": \"0x74\"},"
          "{\"id\": \"either\", \"before\": \"0x0602\", \"any\": [\"0x5D\", \"0x6D\"]},"
          "{\"id\": \"met\", \"at_flag\": \"0x49\", \"once\": \"0x71\"}]}",
          "[either]\nEither.{end}\n[one]\nOne.{end}\n\n[two]\nTwo.{end}\n[place]\nPlace.{end}\n[unwanted]\n{duel mana}{end}\n[night]\nNight.{end}\n[last]\nLast.{end}\n[met]\nMet.{end}\n");
    assert(!notes);
    /* One whose setting is off is never told; its duelist is still the story's. */
    assert(Story_HasDuel(FIRST_ADDED));
    /* Its flags: one set, two clear, and one of its own. */
    assert(Story_Text(0x51F, disc, &first) == disc && !first);
    flags[0x23] = 1;
    flags[39] = 1;
    assert(Story_Text(0x51F, disc, &first) == disc && !first);
    flags[39] = 0;
    /* Another mode's box is not the campaign's. */
    gMain_bActiveModeState = MODE_FREE_DUEL;
    assert(Story_Text(0x51F, disc, &first) == disc && !first && !flags[0x70]);
    gMain_bActiveModeState = MODE_CAMPAIGN;
    assert(Story_Text(0x51F, disc, &first) == disc && first && first != disc && flags[0x70]);
    /* Told once; the next scene of that string waits for its duelists. */
    assert(Story_Text(0x51F, disc, &first) == disc && !first);
    records[1][0] = 1;
    assert(Story_Text(0x51F, disc, &first) == disc && first);
    text = first;
    assert(Story_Text(0x520, disc, &first) == disc && first == text);   /* no "once": every time */
    records[FIRST_ADDED][0] = 1;
    assert(Story_Text(0x520, disc, &first) == disc && !first);
    /* In the disc's place. */
    text = Story_Text(0x601, disc, &first);
    assert(text != disc && !first);
    assert(Story_Text(0x602, disc, &first) == disc && !first);
    /* One of two flags is enough. */
    for (instead = 0x5D; instead <= 0x6D; instead += 0x10) {
        flags[instead] = 1;
        assert(Story_Text(0x602, disc, &first) == disc && first);
        flags[instead] = 0;
    }
    assert(Story_Text(0x602, disc, &first) == disc && !first);
    /* After it: the disc's first, over the scene, which goes on at its end. */
    text = Story_Text(0x5D6, disc, &first);
    assert(text != disc && first == disc && flags[0x74]);
    assert(Story_Text(0x5D6, disc, &first) == disc && !first);
    /* Where a text sets a flag. */
    text = Story_AtFlag(0x6E, &instead);
    assert(text && instead);
    text = Story_AtFlag(0x49, &instead);
    assert(text && !instead && flags[0x71]);
    assert(!Story_AtFlag(0x49, &instead) && !instead && !Story_AtFlag(0x4A, &instead));
    gMain_bActiveModeState = MODE_FREE_DUEL;
    assert(!Story_AtFlag(0x6E, &instead));
    Story_Clear();
    gMain_bActiveModeState = MODE_CAMPAIGN;
    assert(!Story_AtFlag(0x6E, &instead) && Story_Text(0x601, disc, &first) == disc);
}

/* Two that can be told again, and one told once between them. */
static void in_turn(void)
{
    static const char *const order[] = {"c", "a", "b", "a", "b"};
    const unsigned char *first;
    size_t i;
    build("{\"scenes\": [{\"id\": \"a\", \"before\": 7}, {\"id\": \"b\", \"before\": 7, \"unless\": \"0x80\"},"
          "{\"id\": \"c\", \"before\": 7, \"once\": \"0x70\"}, {\"id\": \"d\", \"before\": 8}]}",
          "[a]\nA.{end}\n[b]\nB.{end}\n[c]\nC.{end}\n[d]\nD.{end}\n");
    for (i = 0; i < sizeof order / sizeof order[0]; i++) {
        Story_Text(7, disc, &first);
        assert(first && !strcmp(told_last, order[i]));
    }
    Story_Text(8, disc, &first);
    assert(!strcmp(told_last, "d"));
    Story_Text(7, disc, &first);
    assert(!strcmp(told_last, "a"));
    flags[0x80] = 1;                                    /* the only one left */
    Story_Text(7, disc, &first);
    assert(first && !strcmp(told_last, "a"));
}

static void portraits_and_duels(void)
{
    const unsigned char *first, *at;
    int i;
    build("{\"scenes\": ["
          "{\"id\": \"mage\", \"before\": \"0x0507\", \"once\": \"0x70\", \"won\": \"0x71\"},"
          "{\"id\": \"again\", \"before\": \"0x0507\", \"if\": \"0x71\", \"once\": \"0x72\", \"won\": \"0x73\","
          " \"after\": \"shop\", \"loss\": \"again\"}]}",
          "[mage]\n{face mahad}{face mana dim}Hello.{page}\n{choice 02}Yes{jump @no}\n"
          "{:@no}{face mana lit}{face mahad off}No.{duel mana}{end}\n"
          "[again]\n{duel mana 06 71E0}{end}\n");
    assert(!notes);
    gCampaignSceneIndex = 0x2C;
    gScript_SavePromptSceneOperand = 0x133;
    Story_Text(0x507, disc, &first);
    assert(first);
    /* Two portraits, over {fx 4E} and {fx 4F}: 14th and 15th of the bank, in the order they came. */
    assert(upload_count == 4);
    assert(uploads[0].x == 0x380 + 3 * 24 && uploads[0].y == 2 * 48 && uploads[0].w == 24 && uploads[0].h == 48);
    assert(uploads[1].x == 0x380 && uploads[1].y == 0xF0 + 13 && uploads[1].w == 64 && uploads[1].h == 1);
    assert(uploads[2].x == 0x380 + 4 * 24 && uploads[3].y == 0xF0 + 14);
    assert(uploaded[0] == portraits[FIRST_ADDED + 1] && uploaded[3] == portraits[FIRST_ADDED] + 48 * 48);
    /* The duel, back to the scene it came from, win or lose. */
    at = find(first, 0xF8, 0x0D);
    assert(at[2] == FIRST_ADDED && at[3] == 0x2C && at[4] == 0x2C && at[5] == 0 && at[6] == 0 && at[7] == 0x72);
    gDuel_bPostDuelMainMode = MODE_CAMPAIGN;
    gDuel_bOpponentID = FIRST_ADDED;
    gDuel_bPlayerLost = 1;
    Story_AfterDuel();
    assert(gMain_bActiveModeState == MODE_GAME_OVER && gMain_bReturnMode == MODE_GAME_OVER && !flags[0x71]);
    gMain_bActiveModeState = MODE_CAMPAIGN;
    gDuel_bPlayerLost = 0;
    Story_AfterDuel();
    assert(gMain_bActiveModeState == MODE_CAMPAIGN && flags[0x71] && !flags[0x73]);
    /* Each is on the duelist's record, up to its cap. */
    assert(records[FIRST_ADDED][0] == 1 && records[FIRST_ADDED][1] == 1);
    assert(Story_HasDuel(FIRST_ADDED) && !Story_HasDuel(FIRST_ADDED + 1) && !Story_HasDuel(1));
    /* The second, back to the shop, and lost for free. */
    Story_Text(0x507, disc, &first);
    assert(first);
    at = find(first, 0xF8, 0x0D);
    assert(at[2] == FIRST_ADDED && at[3] == 0x33 && at[4] == 0x33 && at[5] == 6 && at[6] == 0xE0 && at[7] == 0x71);
    gDuel_bPlayerLost = 1;
    Story_AfterDuel();
    assert(gMain_bActiveModeState == MODE_CAMPAIGN && !flags[0x73]);
    /* A Free Duel, a duelist of the disc's and one of no scene are not its business. */
    gDuel_bPlayerLost = 0;
    gDuel_bPostDuelMainMode = MODE_FREE_DUEL;
    Story_AfterDuel();
    assert(!flags[0x73]);
    gDuel_bPostDuelMainMode = MODE_CAMPAIGN;
    for (i = 0; i < 2; i++) {
        gDuel_bOpponentID = (s8)(i ? 1 : FIRST_ADDED + 1);
        gDuel_bPlayerLost = 1;
        Story_AfterDuel();
        assert(gMain_bActiveModeState == MODE_CAMPAIGN);
    }
    gDuel_bOpponentID = FIRST_ADDED;
    gDuel_bPlayerLost = 0;
    Story_AfterDuel();
    assert(flags[0x73] && records[FIRST_ADDED][0] == 2 && records[FIRST_ADDED][1] == 2);
    flags[0x73] = 0;
    Story_AfterDuel();
    assert(records[FIRST_ADDED][0] == 2);
}

static void mistakes(void)
{
    static const struct { const char *scenes, *texts; int notes; } cases[] = {
        {"{\"scenes\": [{\"before\": 1}]}", "[a]\nA.{end}\n", 1},                       /* no id */
        {"{\"scenes\": [{\"id\": \"a\"}]}", "[a]\nA.{end}\n", 1},                       /* told nowhere */
        {"{\"scenes\": [{\"id\": \"a\", \"before\": 1}]}", "[b]\nB.{end}\n", 1},        /* no text */
        {"{\"scenes\": [{\"id\": \"a\", \"before\": \"x\"}]}", "[a]\nA.{end}\n", 1},    /* no number */
        {"{\"scenes\": [{\"id\": \"a\", \"before\": 1, \"beat\": \"Nobody\"}]}", "[a]\nA.{end}\n", 1},
        {"{\"scenes\": [{\"id\": \"a\", \"before\": 1, \"if\": [1, 2, 3, 4, 5, 6, 7]}]}", "[a]\nA.{end}\n", 1},
        {"{\"scenes\": [", "[a]\nA.{end}\n", 1},                                        /* no JSON */
        {"{\"scenes\": [{\"id\": \"a\", \"before\": 1}]}", "[a]\n{face nobody}{duel nobody}A.{end}\n", 2},
        {"{\"scenes\": [{\"id\": \"a\", \"before\": 1, \"once\": \"0x900\"}]}", "[a]\nA.{end}\n", 1},
    };
    size_t i;
    quiet = 1;
    for (i = 0; i < sizeof cases / sizeof cases[0]; i++) {
        build(cases[i].scenes, cases[i].texts);
        if (notes != cases[i].notes) fprintf(stderr, "mistake %d: %d notes\n", (int)i, notes);
        assert(notes == cases[i].notes);
    }
    quiet = 0;
    /* A language without a file has English, and the player's own folder is read too. */
    build("{\"scenes\": [{\"id\": \"a\", \"before\": 1}]}", "[a]\nA.{end}\n");
    put_file("text-en.txt", "[a]\nAn English one.{end}\n");
    language = "fr";
    Story_Clear();
    Story_Build();
    assert(!notes && last_size > 10);
    language = "pt";
}

/* --- the mod the port ships --- */
static void shipped(const char *folder)
{
    static const char *const languages[] = {"pt", "en-us"};
    char path[1024], error[200];
    struct dirent *entry;
    DIR *directory;
    JsonDocument *document;
    const JsonValue *scene;
    size_t i;
    snprintf(path, sizeof path, "%s/duelists", folder);
    directory = opendir(path);
    assert(directory);
    key_count = 0;
    while ((entry = readdir(directory))) {
        char *dot = strrchr(entry->d_name, '.');
        if (!dot || strcmp(dot, ".json")) continue;
        assert(key_count < 88);
        snprintf(keys[key_count++], sizeof keys[0], "%.*s", (int)(dot - entry->d_name), entry->d_name);
    }
    closedir(directory);
    snprintf(path, sizeof path, "%s/story/scenes.json", folder);
    document = Json_ParseFile(path, error, sizeof error);
    assert(document);
    mod_id = "grande-torneio";
    mod_directory = folder;
    /* In each language, and then with the new scenes off: only those with no setting are told. */
    for (i = 0; i < 2 * sizeof languages / sizeof languages[0]; i++) {
        int told = 0, left_out = 0;
        language = languages[i % 2];
        off = i < 2 ? "off" : "cenas";
        notes = 0;
        Story_Clear();
        Story_Build();
        assert(!notes);
        /* Each is there to be told, with only its own conditions met. */
        gMain_bActiveModeState = MODE_CAMPAIGN;
        for (scene = Json_At(Json_Member(Json_Root(document), "scenes"), 0); scene; scene = Json_Next(scene)) {
            const JsonValue *follows = Json_Member(scene, "follows");
            const JsonValue *before = follows ? follows : Json_Member(scene, "before"), *wanted = Json_Member(scene, "if"), *one;
            const JsonValue *any = Json_Member(scene, "any");
            const JsonValue *flag = Json_Member(scene, "at_flag"), *beat = Json_Member(scene, "beat");
            const char *id = Json_String(Json_Member(scene, "id"), "?");
            const unsigned char *first = NULL, *text;
            const int kept = strcmp(Json_String(Json_Member(scene, "setting"), ""), off) != 0;
            int instead, found = 0, visits;
            memset(flags, 0, sizeof flags);
            memset(records, 0, sizeof records);
            for (one = Json_TypeOf(wanted) == JSON_ARRAY ? Json_At(wanted, 0) : wanted; one;
                 one = Json_TypeOf(wanted) == JSON_ARRAY ? Json_Next(one) : NULL)
                flags[Json_Number(one, 0)] = 1;
            if (any) flags[Json_Number(Json_TypeOf(any) == JSON_ARRAY ? Json_At(any, 0) : any, 0)] = 1;
            for (one = Json_TypeOf(beat) == JSON_ARRAY ? Json_At(beat, 0) : beat; one;
                 one = Json_TypeOf(beat) == JSON_ARRAY ? Json_Next(one) : NULL) {
                char identity[128];
                int duelist;
                snprintf(identity, sizeof identity, "x:%s", Json_String(one, ""));
                duelist = Duelists_Find(identity);
                if (duelist < 0) duelist = Duelists_Named(Json_String(one, ""));
                assert(duelist > 0);
                records[duelist][0] = 1;
            }
            upload_count = 0;
            told_last[0] = '\0';
            if (flag) {
                found = Story_AtFlag((int)Json_Number(flag, 0), &instead) != NULL;
            } else {
                /* Others may stand at the same place, one a visit. */
                one = Json_TypeOf(before) == JSON_ARRAY ? Json_At(before, 0) : before;
                for (visits = 0; visits < 8 && strcmp(told_last, id); visits++) {
                    text = Story_Text((int)Json_Number(one, 0), disc, &first);
                    found = first || text != disc;
                }
            }
            if (!kept) {
                assert(strcmp(told_last, id));
                left_out++;
                continue;
            }
            if (!found || strcmp(told_last, id)) fprintf(stderr, "scene %s is never told\n", id);
            assert(found && !strcmp(told_last, id));
            told++;
        }
        assert(told > 0 && (left_out > 0) == (i >= 2));
    }
    off = "off";
    Json_Free(document);
}

int main(int argc, char **argv)
{
    when_they_are_told();
    in_turn();
    portraits_and_duels();
    mistakes();
    drop_files();
    shipped(argc > 1 ? argv[1] : "mods/grande-torneio");
    puts("story: ok");
    return 0;
}
