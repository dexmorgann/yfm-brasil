/* Scenes a mod adds to the campaign (src/pc/free_duel/story.h): a mod of the
 * test's own for every rule of a scene, and the one the port ships
 * (mods/grande-torneio), whose scenes must all be read and compiled, in both
 * its languages, with no complaint. */
#ifdef NDEBUG
#undef NDEBUG
#endif
#include "pc/free_duel/dialog_faces.h"
#include "pc/free_duel/duelists.h"
#include "pc/free_duel/story.h"
#include "pc/debug/log.h"
#include "pc/guest/state.h"
#include "pc/mods/json.h"
#include "pc/mods/mods.h"
#include "pc/text/listing.h"
#include "pc/text/text.h"
#include "types.h"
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
u16 gDuel_awCampaignSceneByOutcome[2];
u16 gDuel_awPlayerDeck[0x600];

/* --- what the module leans on --- */
static int notes, quiet;
static char noted[256];         /* the last one */
void Mods_Note(const char *mod, const char *format, ...)
{
    va_list values;
    notes++;
    va_start(values, format);
    vsnprintf(noted, sizeof noted, format, values);
    va_end(values);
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
    static const struct { const char *name; int duelist; } disc_names[] = {
        {"Simon Muran", 1}, {"Kaiba", 17}, {"Seto 2nd", 32}, {"Guardian Neku", 34}, {"Heishin 2nd", 35},
        {"Seto 3rd", 36}, {"DarkNite", 37}, {"Nitemare", 38}};
    size_t i;
    if (text[0] >= '0' && text[0] <= '9') return atoi(text);
    for (i = 0; i < sizeof disc_names / sizeof disc_names[0]; i++)
        if (!strcmp(text, disc_names[i].name)) return disc_names[i].duelist;
    return -1;
}
unsigned short *Duelists_RecordSlot(void *state, int duelist)
{
    assert(state == gDuel_awPlayerDeck);
    return records[duelist];
}
static unsigned char portraits[128][48 * 48 + 128];
/* The disc's have none of their own, but the ones a mod gives one to. */
static int own_portrait = -1;
const unsigned char *Duelists_Portrait(int duelist)
{
    return duelist >= FIRST_ADDED || duelist == own_portrait ? portraits[duelist] : NULL;
}

/* A state of one chunk. */
static struct { char tag[32]; unsigned char data[1024]; size_t size; } kept;
static int loading;
int Memories_StateLoading(const MemoriesState *state) { (void)state; return loading; }
int Memories_StateChunk(MemoriesState *state, const char *tag, const MemoriesStateField *fields, size_t count)
{
    (void)state;
    assert(count == 1 && fields->size <= sizeof kept.data);
    if (loading) {
        if (strcmp(tag, kept.tag) || fields->size != kept.size) return 0;
        memcpy(fields->data, kept.data, kept.size);
        return 1;
    }
    snprintf(kept.tag, sizeof kept.tag, "%s", tag);
    memcpy(kept.data, fields->data, kept.size = fields->size);
    return 0;
}

int TextEntries_PageLetters(int channel) { return channel == 0 ? 279 : 219; }
static int encode(uint32_t character)
{
    if (character == ' ') return 0;
    if (character < 0x7F) return (int)(character - ' ');
    return character < 0x500 ? (int)character : -1;
}
/* Kept while the test runs, as the game keeps its own: the scenes point into them. */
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
static size_t last_size;
const unsigned char *Text_CompileOwnSaying(const char *listing, int id, size_t *size,
                                           void (*said)(void *context, int line, const char *message), void *context)
{
    static const uint32_t bases[TEXT_BANK_COUNT] = {0x801B0000u, 0x801C0000u, 0x801D0000u};
    TextUnit *unit = keep_text(TextListing_Compile(listing, strlen(listing), bases, NULL, 0, encode, said, context));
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

int Text_Within(const unsigned char *cursor, const unsigned char *text, size_t size)
{
    return (uintptr_t)cursor - (uintptr_t)text <= size;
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

/* Where the {end} of `text` leaves the box's stream. */
static const unsigned char *ended(const unsigned char *text)
{
    while (*text != 0xFF) text++;
    return text + 1;
}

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
    /* After it: nothing when the box opens, and the scene where its text ends. */
    assert(Story_Text(0x5D6, disc, &first) == disc && !first && !flags[0x74]);
    assert(!Story_After(0x5D7) && !Story_After(0x51F));
    gMain_bActiveModeState = MODE_FREE_DUEL;            /* it started a duel, say */
    assert(!Story_After(0x5D6) && !flags[0x74]);
    gMain_bActiveModeState = MODE_CAMPAIGN;
    assert(Story_After(0x5D6) && flags[0x74] && !Story_After(0x5D6));
    /* Where a text sets a flag; the scene that stands there sets it itself. */
    text = Story_AtFlag(0x6E, disc, &instead);
    assert(text && instead);
    assert(!Story_AtFlag(0x6E, text + 3, &instead) && !instead);
    assert(!Story_AtFlag(0x6E, ended(text), &instead) && !instead);
    text = Story_AtFlag(0x49, disc, &instead);
    assert(text && !instead && flags[0x71]);
    assert(!Story_AtFlag(0x49, disc, &instead) && !instead && !Story_AtFlag(0x4A, disc, &instead));
    gMain_bActiveModeState = MODE_FREE_DUEL;
    assert(!Story_AtFlag(0x6E, disc, &instead));
    Story_Clear();
    gMain_bActiveModeState = MODE_CAMPAIGN;
    assert(!Story_AtFlag(0x6E, disc, &instead) && Story_Text(0x601, disc, &first) == disc);
    assert(!Story_After(0x5D6));
}

/* One before a text and one after it, both told; the one after has none after
 * itself, wherever it ends, and is looked for with the flags as the text
 * leaves them. */
static void around_a_text(void)
{
    const unsigned char *first;
    build("{\"scenes\": [{\"id\": \"opens\", \"before\": 5, \"once\": \"0x70\"},"
          "{\"id\": \"closes\", \"follows\": 5, \"if\": \"0x80\"}, {\"id\": \"never\", \"follows\": 5},"
          "{\"id\": \"place\", \"before\": 6, \"instead\": true}, {\"id\": \"then\", \"follows\": 6}]}",
          "[opens]\nA.{end}\n[closes]\nB.{end}\n[never]\nC.{end}\n[place]\nD.{end}\n[then]\nE.{end}\n");
    assert(!notes);
    assert(Story_Text(5, disc, &first) == disc && first && !strcmp(told_last, "opens"));
    flags[0x80] = 1;                                    /* the disc's own text sets it */
    assert(Story_After(5) && !strcmp(told_last, "closes") && !Story_After(TEXT_OWN_STORY));
    flags[0x80] = 0;
    assert(Story_Text(5, disc, &first) == disc && !first);
    assert(Story_After(5) && !strcmp(told_last, "never") && !Story_After(TEXT_OWN_STORY));
    /* After one that stood in the text's place too. */
    assert(Story_Text(6, disc, &first) != disc && !first && Story_After(6) && !strcmp(told_last, "then"));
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
    /* Two places: a visit to one takes nobody's turn at the other, however they alternate. */
    build("{\"scenes\": [{\"id\": \"a\", \"before\": 7}, {\"id\": \"b\", \"before\": 7},"
          "{\"id\": \"c\", \"before\": 8}, {\"id\": \"d\", \"before\": 8}]}",
          "[a]\nA.{end}\n[b]\nB.{end}\n[c]\nC.{end}\n[d]\nD.{end}\n");
    for (i = 0; i < 6; i++) {
        Story_Text(7, disc, &first);
        assert(!strcmp(told_last, i % 2 ? "b" : "a"));
        Story_Text(8, disc, &first);
        assert(!strcmp(told_last, i % 2 ? "d" : "c"));
    }
    /* A state has whose turn it is, in another run of the program too. */
    Story_Text(7, disc, &first);
    assert(!strcmp(told_last, "a"));
    loading = 0;
    Story_State(NULL);
    Story_Text(7, disc, &first);
    assert(!strcmp(told_last, "b"));
    loading = 1;
    Story_Clear();
    Story_Build();
    Story_State(NULL);
    Story_Text(7, disc, &first);
    assert(!strcmp(told_last, "b"));
    /* One from before there was any: back to the first. */
    kept.tag[0] = '\0';
    Story_State(NULL);
    Story_Text(7, disc, &first);
    assert(!strcmp(told_last, "a"));
}

/* Where a text starts a duel: told once, and not over a scene's own. */
static void before_a_duel(void)
{
    const unsigned char *first, *text;
    build("{\"scenes\": ["
          "{\"id\": \"door\", \"at_duel\": [\"Kaiba\", \"Simon Muran\"], \"if\": \"0x47\", \"once\": \"0x70\"},"
          "{\"id\": \"back\", \"before\": \"0x05D9\", \"instead\": true}]}",
          "[door]\nOr later?{page}{end}\n[back]\n{f8 11 00}{f8 0D 11 86 87 00 10 72}{end}\n");
    assert(!notes);
    assert(!Story_BeforeDuel(17, disc) && !flags[0x70]);          /* its flag is clear */
    flags[0x47] = 1;
    assert(!Story_BeforeDuel(16, disc));
    gMain_bActiveModeState = MODE_FREE_DUEL;
    assert(!Story_BeforeDuel(17, disc) && !flags[0x70]);
    gMain_bActiveModeState = MODE_CAMPAIGN;
    text = Story_Text(0x5D9, disc, &first);
    assert(text != disc && !Story_BeforeDuel(17, find(text, 0xF8, 0x0D) + 2) && !flags[0x70]);
    assert(Story_BeforeDuel(17, disc) && flags[0x70] && !strcmp(told_last, "door"));
    assert(!Story_BeforeDuel(17, disc));
    flags[0x70] = 0;
    assert(Story_BeforeDuel(1, disc) && !Story_BeforeDuel(1, disc));
    /* With no "once" it would be told again and again. */
    quiet = 1;
    build("{\"scenes\": [{\"id\": \"door\", \"at_duel\": \"17\"}]}", "[door]\nOr later?{end}\n");
    quiet = 0;
    assert(notes == 1 && strstr(noted, "\"once\""));
    assert(!Story_BeforeDuel(17, disc));
}

/* The text starts the duel at `at`, and the game reads it (Text_StartCampaignDuel). */
static void duel_starts(const unsigned char *at)
{
    gDuel_bOpponentID = (s8)at[2];
    gDuel_awCampaignSceneByOutcome[0] = at[3];
    gDuel_awCampaignSceneByOutcome[1] = at[4];
    gDuel_bPostDuelMainMode = MODE_CAMPAIGN;
    Story_DuelStarts();
}

static void duel_ends(int lost)
{
    gMain_bActiveModeState = MODE_CAMPAIGN;
    gMain_bReturnMode = 0;
    gDuel_bPlayerLost = (u8)lost;
    Story_AfterDuel();
}

static void portraits_and_duels(void)
{
    const unsigned char *first, *at;
    int i;
    build("{\"scenes\": ["
          "{\"id\": \"mage\", \"before\": \"0x0507\", \"once\": \"0x70\", \"won\": \"0x71\"},"
          "{\"id\": \"again\", \"before\": \"0x0507\", \"if\": \"0x71\", \"once\": \"0x72\", \"won\": \"0x73\","
          " \"after\": \"shop\", \"loss\": \"again\"},"
          "{\"id\": \"many\", \"before\": 9, \"won\": \"0x74\"}]}",
          "[mage]\n{face mahad}{face mana}Hello, {call L125A}.{page}\n{choice 02}Yes{jump @no}\n"
          "{:@no}{face mana}{face mahad off}No.{duel mana}{end}\n"
          "[again]\n{duel mana 06 71E0}\n"
          "[many]\n{choose 02 @b @c @d @e}\n{:@a}{duel mana}\n{:@b} {:@too}{duel Kaiba 01} {end}\r\n{:@c}{duel mana 02}{end}\n"
          "{:@d}{duel mahad}\n{:@e}{duel 1}{end}\n");
    assert(!notes);
    gCampaignSceneIndex = 0x2C;
    gScript_SavePromptSceneOperand = 0x133;
    Story_Text(0x507, disc, &first);
    assert(first);
    /* Each portrait by its duelist's number, and taken away by it. */
    at = first;
    assert(at[0] == 0xF6 && at[1] == DIALOG_FACE_OF(FIRST_ADDED + 1) && at[2] == 0x00);
    assert(at[3] == 0xF6 && at[4] == DIALOG_FACE_OF(FIRST_ADDED) && at[5] == 0x00);
    assert(find(first, DIALOG_FACE_OF(FIRST_ADDED + 1), 0x80));
    /* The duel, back to the scene it came from, win or lose. The text says so
     * without its number, and has not changed by the time the duel starts. */
    at = find(first, 0xF8, 0x0D);
    assert(at[2] == FIRST_ADDED && at[3] == STORY_BACK_HERE && at[4] == 1 && at[5] == 0 && at[6] == 0 && at[7] == 0x72);
    assert(at[8] == 0xFF);
    duel_starts(at);
    assert(gDuel_awCampaignSceneByOutcome[0] == 0x012C && gDuel_awCampaignSceneByOutcome[1] == 0x012C);
    assert(Story_HadDuel());
    duel_ends(1);
    assert(gMain_bActiveModeState == MODE_GAME_OVER && gMain_bReturnMode == MODE_GAME_OVER && !flags[0x71]);
    duel_ends(0);
    assert(gMain_bActiveModeState == MODE_CAMPAIGN && flags[0x71] && !flags[0x73]);
    /* Each is on the duelist's record, up to its cap. */
    assert(records[FIRST_ADDED][0] == 1 && records[FIRST_ADDED][1] == 1);
    /* The second, back to the shop, and lost for free. */
    Story_Text(0x507, disc, &first);
    assert(first);
    at = find(first, 0xF8, 0x0D);
    assert(at[2] == FIRST_ADDED && at[3] == STORY_BACK_TO_SHOP && at[4] == 2 && at[5] == 6 && at[6] == 0xE0 && at[7] == 0x71);
    assert(at[8] == 0xFF);                              /* the end, with no {end} written */
    gScript_SavePromptSceneOperand = 0;                 /* to no shop yet: back here too */
    duel_starts(at);
    assert(gDuel_awCampaignSceneByOutcome[0] == 0x022C && gDuel_awCampaignSceneByOutcome[1] == 0x022C);
    gScript_SavePromptSceneOperand = 0x133;
    duel_starts(at);
    assert(gDuel_awCampaignSceneByOutcome[0] == 0x0233 && gDuel_awCampaignSceneByOutcome[1] == 0x0233);
    duel_ends(1);
    assert(gMain_bActiveModeState == MODE_CAMPAIGN && !flags[0x73]);
    /* It is the scene's duel in a state too, whatever was told since, and once: not the first's again. */
    flags[0x71] = 0;
    duel_ends(0);
    assert(!flags[0x71] && flags[0x73] && records[FIRST_ADDED][0] == 2 && records[FIRST_ADDED][1] == 2);
    flags[0x73] = 0;
    /* A Free Duel, one of the disc's own and one of a tournament's rival are not its business. */
    gDuel_bPostDuelMainMode = MODE_FREE_DUEL;
    assert(!Story_HadDuel());
    duel_ends(0);
    assert(!flags[0x73]);
    for (i = 0; i < 2; i++) {
        static const unsigned char other[2][5] = {{0xF8, 0x0D, 17, 0x21, 0x22},
                                                  {0xF8, 0x0D, FIRST_ADDED, STORY_BACK_TO_SHOP, 0}};
        duel_starts(other[i]);
        assert(gDuel_awCampaignSceneByOutcome[0] == (i ? 0x33 : 0x21) && gDuel_awCampaignSceneByOutcome[1] == (i ? 0x33 : 0x22));
        assert(!Story_HadDuel());
        duel_ends(1);
        assert(gMain_bActiveModeState == MODE_CAMPAIGN);
        duel_ends(0);
        assert(!flags[0x73]);
    }
    /* A scene with several, one of them against a duelist of the disc's: each on its own record. */
    memset(records, 0, sizeof records);
    Story_Text(9, disc, &first);
    assert(first);
    for (at = first, i = 0; i < 5; i++, at += 9) {
        static const int against[] = {FIRST_ADDED, 17, FIRST_ADDED, FIRST_ADDED + 1, 1};
        at = find(at, 0xF8, 0x0D);
        assert(at[2] == against[i] && at[3] == STORY_BACK_HERE && at[4] == 3 && at[8] == 0xFF);
        duel_starts(at);
        flags[0x74] = 0;
        duel_ends(0);
        assert(flags[0x74] && records[against[i]][0] == (i == 2 ? 2 : 1));
    }
    assert(Story_HasDuel(FIRST_ADDED) && Story_HasDuel(FIRST_ADDED + 1) && Story_HasDuel(17) && Story_HasDuel(1) &&
           !Story_HasDuel(2));
}

/* A scene with a mistake is not told, and Mods says one thing of it. */
static void mistakes(void)
{
#define ONE(more) "{\"scenes\": [{\"id\": \"a\", \"before\": 1" more "}]}"
    static const struct { const char *scenes, *texts; } cases[] = {
        {"{\"scenes\": [{\"before\": 1}]}", "[a]\nA.{end}\n"},                       /* no id */
        {"{\"scenes\": [{\"id\": \"a\"}]}", "[a]\nA.{end}\n"},                       /* told nowhere */
        {"{\"scenes\": [", "[a]\nA.{end}\n"},                                        /* no JSON */
        {"{\"scenes\": [{\"id\": \"a\", \"before\": \"x\"}]}", "[a]\nA.{end}\n"},    /* no number */
        {ONE(""), "[b]\nB.{end}\n"},                                                  /* no text */
        {ONE(", \"beat\": \"Nobody\""), "[a]\nA.{end}\n"},
        {ONE(", \"if\": [1, 2, 3, 4, 5, 6, 7]"), "[a]\nA.{end}\n"},
        {ONE(", \"if\": \"0x800\""), "[a]\nA.{end}\n"},                              /* past the flags */
        {ONE(", \"unless\": 0"), "[a]\nA.{end}\n"},
        {ONE(", \"once\": \"0x900\""), "[a]\nA.{end}\n"},
        {ONE(", \"after\": \"the shop\""), "[a]\nA.{end}\n"},
        {ONE(", \"loss\": true"), "[a]\nA.{end}\n"},
        {ONE(""), "[a]\n{face nobody}{duel nobody}A.{end}\n"},
        {ONE(""), "[a]\n{duel nobody}{end}\n"},
        {ONE(""), "[a]\n{face Kaiba}A.{end}\n"},                                       /* none of its own */
        {ONE(""), "[a]\n{face mana dim}A.{end}\n"},
        {ONE(""), "[a]\n{duel 1}\n{:@a}{duel 2}\n{:@b}{duel 3}\n{:@c}{duel 1}\n{:@d}{duel 4}\n{:@e}{duel 5}\n"},
        {ONE(""), "[a]\n{duel mana}A.{end}\n"},                                        /* told to nobody */
        {ONE(""), "[a]\nA.{jump L1DE5}\n"},                                            /* the disc's label */
        {ONE(""), "[a]\n{:L1DE5}A.{jump @a}\n{:@a}{end}\n"},
        {ONE(""), "[a]\n{:L125A}A.{end}\n"},                                           /* the player's name */
        {ONE(""), "[a]\n{:@b}A.{jump @c}\n{:@d}{end}\n"},                              /* mistyped */
        {ONE(""), "[a]\nA.{:@b}B.{jump @b}\n"},                                        /* a label in a line */
        {ONE(""), "[a]\nA.{jump @b}\n {:@b}B.{end}\n"},
        {ONE(""), "[a]\nA.{jump b}\n{:@b}{end}\n"},                                    /* no "@": a number */
        {ONE(""), "[a]\nA.{:b}\n{end}\n"},
        {ONE(""), "[a]\n{if 0026 1DE5}A.{end}\n"},                                       /* the disc's by numbers */
        {ONE(""), "[a]\n{choice 02}A.\nB.{choose 80 @b L0102}\n{:@b}{end}\n"},
        {ONE(""), "[a]\n{choice 0A 01 @b 102}A.\n{:@b}{end}\n"},
        {ONE(""), "[a]\nA.{f8 27 @b 102}{end}\n{:@b}{end}\n"},
        {ONE(""), "[a]\nA.\n\nB.{pge}C.{end}\n"},
        {ONE(""), "[a]\nA.{fx 4K 00}{end}\n"},
        {ONE(""), "[a]\nA.{end\n"},
    };
    const unsigned char *first;
    size_t i;
    quiet = 1;
    for (i = 0; i < sizeof cases / sizeof cases[0]; i++) {
        build(cases[i].scenes, cases[i].texts);
        if (notes != 1) fprintf(stderr, "mistake %d: %d notes\n", (int)i, notes);
        assert(notes == 1);
        assert(Story_Text(1, disc, &first) == disc && !first);
    }
    /* Where it is, by the lines under its "[a]". */
    build(ONE(""), "[a]\nA.\n\nB.{pge}C.{end}\n");
    assert(!strcmp(noted, "story: scene a: line 3: unknown code {pge}"));
    quiet = 0;
    /* One of the disc's that a mod gave a portrait to has it. */
    own_portrait = 17;
    build(ONE(""), "\xEF\xBB\xBF[a]\n{face Kaiba}A.{end}\n");
    Story_Text(1, disc, &first);
    assert(!notes && first && first[0] == 0xF6 && first[1] == DIALOG_FACE_OF(17));   /* and a byte-order mark is no text */
    own_portrait = -1;
    /* And every way to go somewhere that is right. */
    build(ONE(""), "[a]\n{:@a}{:@b} {:@c}{call L125A}{choice 0A 01}A.\nB.{choose 80 @b 0}\r\n"
                   "{:@d}{if 0026 @c}{f8 27 @a @b}{f8 11 03}C.{jump @d}\nIn no text.\n");
    assert(!notes);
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
            const JsonValue *duel = Json_Member(scene, "at_duel");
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
            told_last[0] = '\0';
            if (flag) {
                found = Story_AtFlag((int)Json_Number(flag, 0), disc, &instead) != NULL;
            } else if (duel) {
                found = Story_BeforeDuel(Duelists_Named(Json_String(duel, "")), disc) != NULL;
            } else {
                /* Others may stand at the same place, one a visit. */
                one = Json_TypeOf(before) == JSON_ARRAY ? Json_At(before, 0) : before;
                for (visits = 0; visits < 8 && strcmp(told_last, id); visits++) {
                    text = follows ? Story_After((int)Json_Number(one, 0))
                                   : Story_Text((int)Json_Number(one, 0), disc, &first);
                    found = first || (text && text != disc);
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
    around_a_text();
    in_turn();
    before_a_duel();
    portraits_and_duels();
    mistakes();
    drop_files();
    shipped(argc > 1 ? argv[1] : "mods/grande-torneio");
    free_texts();
    puts("story: ok");
    return 0;
}
