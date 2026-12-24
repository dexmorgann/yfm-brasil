/* Scenes a mod adds to the campaign (story.h, notes/historia.md). */
#include "story.h"
#include "dialog_faces.h"
#include "duelists.h"
#include "game/campaign_flags.h"
#include "pc/cards/tables.h"
#include "pc/compat/fs.h"
#include "pc/debug/log.h"
#include "pc/guest/state.h"
#include "pc/mods/json.h"
#include "pc/mods/mods.h"
#include "pc/platform/paths.h"
#include "pc/text/language.h"
#include "pc/text/text.h"
#include "types.h"
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SCENES_MAX 128
#define WORD_MAX 48                    /* a scene's id, a duelist's key, a label's name */
#define TEXT_MAX 0x4000                /* a scene's text, as a listing */
#define LIST_MAX 6                     /* strings, flags or duelists in one list */
#define LABELS_MAX 48
#define DUELS_MAX 4                    /* the duelists one scene has duels with */

typedef struct {
    char id[WORD_MAX];
    int strings[LIST_MAX], string_count, follows, at_flag, instead;
    int set[LIST_MAX], set_count, clear[LIST_MAX], clear_count, any[LIST_MAX], any_count;
    int beat[LIST_MAX], beat_count, not_beat[LIST_MAX], not_beat_count;
    int at_duel[LIST_MAX], at_duel_count;
    int once, won;                     /* flags, 0 none */
    int to_shop, again;
    int off;                           /* its setting is: never told, but its duelist is still the story's */
    int duels[DUELS_MAX], duel_count;  /* the duelists it has one with */
    const unsigned char *text;
    size_t size;
} Scene;

static Scene scenes[SCENES_MAX];
static int scene_count;

/* Whose turn it is among the scenes with no "once" that share a place: when
 * each was last told, counted in tellings, 0 for never. */
static struct {
    unsigned tellings, told[SCENES_MAX];
} turns;

/* The game's own, by the types and numbers its headers give them
 * (script_scene.h, main_modes.h, main_mode_state.h, duel_session_controls.h,
 * save_data.h), which only the game's units can include. */
#define MODE_CAMPAIGN 2
#define MODE_GAME_OVER 12
#define MODE_NUMBER 0x1F
extern u8 gMain_bActiveModeState, gMain_bReturnMode, gDuel_bPostDuelMainMode, gDuel_bPlayerLost;
extern u8 gCampaignSceneIndex;
extern s8 gDuel_bOpponentID;
extern u16 gScript_SavePromptSceneOperand;
extern u16 gDuel_awCampaignSceneByOutcome[];   /* after a win, after a loss; the game reads their low byte */
extern u16 gDuel_awPlayerDeck[];       /* the running save's start (SaveDataState) */

/* --- scenes.json ----------------------------------------------------------- */

/* A duelist a scene names: one of this mod's by its id, or any by its name. */
static int duelist_named(const char *mod, const char *key)
{
    char identity[2 * WORD_MAX];
    int duelist;
    snprintf(identity, sizeof identity, "%s:%s", mod, key);
    duelist = Duelists_Find(identity);
    return duelist >= 0 ? duelist : Duelists_Named(key);
}

/* What a list is of, and the most one of them is. */
enum { DUELISTS, STRINGS = 0xFFFF, FLAGS = CAMPAIGN_FLAG_ID_MASK };

/* One of them or a list; the count, -1 for a mistake. */
static int read_list(const char *mod, const char *where, const JsonValue *scene, const char *name, int of, int *out)
{
    const JsonValue *value = Json_Member(scene, name), *item;
    int count = 0;
    if (!value) return 0;
    for (item = Json_TypeOf(value) == JSON_ARRAY ? Json_At(value, 0) : value; item;
         item = Json_TypeOf(value) == JSON_ARRAY ? Json_Next(item) : NULL) {
        const char *word = Json_String(item, NULL);
        const long number = of != DUELISTS ? Json_Number(item, -1) : word ? duelist_named(mod, word) : -1;
        if (count == LIST_MAX || number < (of == FLAGS) || (of != DUELISTS && number > of)) {
            Mods_Note(mod, "%s: \"%s\" is up to %d %s", where, name, LIST_MAX,
                      of == DUELISTS ? "duelists, by name or id" :
                      of == STRINGS ? "numbers, as \"0x051F\"" : "story flags, as \"0x26\"");
            return -1;
        }
        out[count++] = (int)number;
    }
    return count;
}

/* The flag, 0 for none, -1 for a mistake. */
static int read_flag(const char *mod, const char *where, const JsonValue *scene, const char *name)
{
    const JsonValue *value = Json_Member(scene, name);
    const long flag = Json_Number(value, 0);
    if (!value) return 0;
    if (flag > 0 && flag <= CAMPAIGN_FLAG_ID_MASK) return (int)flag;
    Mods_Note(mod, "%s: \"%s\" is a story flag, 0x1 to 0x%X", where, name, CAMPAIGN_FLAG_ID_MASK);
    return -1;
}

/* Whether `name` is there, with the one word it takes; -1 for another. */
static int read_word(const char *mod, const char *where, const JsonValue *scene, const char *name, const char *word)
{
    const JsonValue *value = Json_Member(scene, name);
    if (!value) return 0;
    if (!strcmp(Json_String(value, ""), word)) return 1;
    Mods_Note(mod, "%s: \"%s\" can only be \"%s\"", where, name, word);
    return -1;
}

static int read_scene(const char *mod, const JsonValue *entry, int index, Scene *scene)
{
    const char *id = Json_String(Json_Member(entry, "id"), NULL);
    char where[WORD_MAX + 24];
    memset(scene, 0, sizeof *scene);
    if (!id || !id[0] || strlen(id) >= sizeof scene->id) {
        Mods_Note(mod, "story: scene %d needs an \"id\" of up to %d letters", index + 1, WORD_MAX - 1);
        return 0;
    }
    snprintf(scene->id, sizeof scene->id, "%s", id);
    snprintf(where, sizeof where, "story: scene %s", id);
    scene->follows = Json_Member(entry, "follows") != NULL;
    scene->instead = Json_Bool(Json_Member(entry, "instead"), 0);
    if ((scene->string_count = read_list(mod, where, entry, scene->follows ? "follows" : "before", STRINGS,
                                         scene->strings)) < 0 ||
        (scene->set_count = read_list(mod, where, entry, "if", FLAGS, scene->set)) < 0 ||
        (scene->clear_count = read_list(mod, where, entry, "unless", FLAGS, scene->clear)) < 0 ||
        (scene->any_count = read_list(mod, where, entry, "any", FLAGS, scene->any)) < 0 ||
        (scene->beat_count = read_list(mod, where, entry, "beat", DUELISTS, scene->beat)) < 0 ||
        (scene->not_beat_count = read_list(mod, where, entry, "not_beat", DUELISTS, scene->not_beat)) < 0 ||
        (scene->at_duel_count = read_list(mod, where, entry, "at_duel", DUELISTS, scene->at_duel)) < 0 ||
        (scene->at_flag = read_flag(mod, where, entry, "at_flag")) < 0 ||
        (scene->once = read_flag(mod, where, entry, "once")) < 0 ||
        (scene->won = read_flag(mod, where, entry, "won")) < 0 ||
        (scene->to_shop = read_word(mod, where, entry, "after", "shop")) < 0 ||
        (scene->again = read_word(mod, where, entry, "loss", "again")) < 0)
        return 0;
    if (!scene->string_count && !scene->at_flag && !scene->at_duel_count) {
        Mods_Note(mod, "%s: a scene is told \"before\" a string, or \"follows\" it, or \"at_flag\", or \"at_duel\"", where);
        return 0;
    }
    if (scene->at_duel_count && !scene->once) {
        Mods_Note(mod, "%s: a scene told \"at_duel\" has a \"once\"", where);
        return 0;
    }
    return 1;
}

/* --- text-<language>.txt --------------------------------------------------- */

static char *read_file(const char *path)
{
    FILE *file = fopen(path, "rb");
    char *text = NULL;
    long size;
    if (!file) return NULL;
    if (!fseek(file, 0, SEEK_END) && (size = ftell(file)) >= 0 && !fseek(file, 0, SEEK_SET) &&
        (text = malloc((size_t)size + 1)))
        text[fread(text, 1, (size_t)size, file)] = '\0';
    fclose(file);
    return text;
}

static char *read_texts(const char *directory)
{
    char path[1024];
    char *text = NULL;
    if (snprintf(path, sizeof path, "%s/story/text-%s.txt", directory, Language_Code(Language_Current())) <
        (int)sizeof path)
        text = read_file(path);
    if (!text && snprintf(path, sizeof path, "%s/story/text-en.txt", directory) < (int)sizeof path)
        text = read_file(path);
    if (text && !strncmp(text, "\xEF\xBB\xBF", 3)) memmove(text, text + 3, strlen(text + 3) + 1);   /* a byte-order mark */
    return text;
}

/* Item `id`'s text: from the line after "[id]" to the next item or the end. */
static const char *item_of(const char *texts, const char *id, size_t *length)
{
    const size_t size = strlen(id);
    const char *line = texts, *from = NULL;
    while (line && *line) {
        const char *next = strchr(line, '\n');
        if (line[0] == '[') {
            if (from) break;
            if (!strncmp(line + 1, id, size) && line[size + 1] == ']') from = next ? next + 1 : line + strlen(line);
        }
        line = next ? next + 1 : line + strlen(line);
    }
    if (!from) return NULL;
    while (line > from && (line[-1] == '\n' || line[-1] == '\r')) line--;
    *length = (size_t)(line - from);
    return from;
}

typedef struct {
    const char *mod, *where;
    Scene *scene;
    char out[TEXT_MAX];
    size_t used;
    int full, wrong;                   /* no room for it; how many mistakes, each of which leaves it out */
    enum { IN_LINE, LINE_START, AFTER_LABEL } at;   /* a label starts a line, or comes after one that does */
    char labels[LABELS_MAX][WORD_MAX];
    unsigned char defined[LABELS_MAX];
    int label_count;
} Writer;

/* A scene with a mistake is not told: Mods says the first, the log the rest. */
static void mistake(Writer *writer, const char *format, ...)
{
    char message[256];
    va_list values;
    va_start(values, format);
    vsnprintf(message, sizeof message, format, values);
    va_end(values);
    if (writer->wrong++) LOG(LOG_MODS, "%s: %s", writer->where, message);
    else Mods_Note(writer->mod, "%s: %s", writer->where, message);
}

static void put(Writer *writer, const char *text, size_t length)
{
    if (length >= sizeof writer->out - writer->used) {
        writer->full = 1;
        return;
    }
    memcpy(writer->out + writer->used, text, length);
    writer->used += length;
    writer->out[writer->used] = '\0';
}

static void put_words(Writer *writer, const char *text) { put(writer, text, strlen(text)); }

/* {face mana off}. The game dims and lights only the large characters, so
 * there is no more to say of a portrait. */
static void put_face(Writer *writer, const char *key, const char *how)
{
    const int duelist = duelist_named(writer->mod, key);
    char code[24];
    if (duelist < 0 || (how[0] && strcmp(how, "off"))) {
        mistake(writer, "{face %s%s%s} is {face duelist} or {face duelist off}", key, how[0] ? " " : "", how);
        return;
    }
    if (!Duelists_Portrait(duelist)) {
        mistake(writer, "{face %s}: that duelist has no portrait of its own; the disc's are {fx 41 00} to {fx 59 00}",
                key);
        return;
    }
    snprintf(code, sizeof code, "{fx %02X %02X}", (unsigned)DIALOG_FACE_OF(duelist), how[0] ? 0x80 : 0x00);
    put_words(writer, code);
}

/* {duel mana 00 7200}: the disc's own code for a duel, where the scene to go
 * back to is one of story.h's two marks and, in place of the one after a loss,
 * the number of this scene, 1 up (Story_DuelStarts). */
static void put_duel(Writer *writer, const char *key, const char *field, const char *song)
{
    const int duelist = duelist_named(writer->mod, key);
    const unsigned music = song[0] ? (unsigned)strtoul(song, NULL, 16) : 0x7200;
    Scene *scene = writer->scene;
    char code[64];
    int i;
    if (duelist <= 0 || duelist > 0x7F) {
        mistake(writer, "{duel %s} is against no duelist", key);
        return;
    }
    for (i = 0; i < scene->duel_count && scene->duels[i] != duelist; i++) {
    }
    if (i == DUELS_MAX) {
        mistake(writer, "a scene has duels with up to %d duelists", DUELS_MAX);
        return;
    }
    if (i == scene->duel_count) scene->duels[scene->duel_count++] = duelist;
    snprintf(code, sizeof code, "{f8 11 00}{f8 0D %02X %02X %02X %02X %02X %02X}", (unsigned)duelist,
             scene->to_shop ? STORY_BACK_TO_SHOP : STORY_BACK_HERE, (unsigned)(scene - scenes) + 1,
             (unsigned)strtoul(field, NULL, 16) & 0xFF, music & 0xFF, music >> 8 & 0xFF);
    put_words(writer, code);
}

/* A label by name, "@name", is one by number to the listing: past every
 * offset of the disc's bank a text there jumps to. */
static void put_label(Writer *writer, const char *name, int defines)
{
    char number[8];
    int i;
    for (i = 0; i < writer->label_count && strcmp(writer->labels[i], name); i++) {
    }
    if (i == LABELS_MAX) {
        mistake(writer, "more than %d labels", LABELS_MAX);
        return;
    }
    if (i == writer->label_count) snprintf(writer->labels[writer->label_count++], WORD_MAX, "%s", name);
    if (defines) writer->defined[i] = 1;
    snprintf(number, sizeof number, "LF%03X", (unsigned)i & 0xFFF);
    put_words(writer, number);
}

/* Whether word `n` of a code is a place the text goes to (listing.c). */
static int is_place(const char *name, const char *control, int n)
{
    const unsigned kind = (unsigned)strtoul(control, NULL, 16);
    if (!strcmp(name, "jump") || !strcmp(name, "call")) return n == 1;
    if (!strcmp(name, "if")) return n == 2;
    if (!strcmp(name, "choose") || !strcmp(name, "choice")) return n >= (kind & 8 ? 3 : 2);
    return !strcmp(name, "f8") && n >= 2 && (kind == 0x17 || kind == 0x18 || kind == 0x27 || kind == 0x28);
}

/* A scene goes to labels of its own, to the end, 0, or to the player's name.
 * Any other place of the disc's is there in one language's text, and in the
 * middle of something else in the others. */
static int may_go_to(const char *place)
{
    return place[0] == '@' || !strcmp(place, "L125A") || !place[strspn(place, "0")];
}

/* One {code}; 1 for a duel, after which nothing more is told. */
static int write_code(Writer *writer, const char *inside, size_t length)
{
    char code[256], words[4][WORD_MAX] = {"", "", "", ""};
    const int label = length > 0 && inside[0] == ':';
    size_t i;
    int n = 0;
    if (length >= sizeof code) {
        writer->full = 1;
        return 0;
    }
    memcpy(code, inside, length);
    code[length] = '\0';
    if (label && code[1] != '@') mistake(writer, "{%s}: a label of a scene's has a name, {:@name}", code);
    /* Anywhere else it would be no label, and a jump to it one to whatever
     * scene before this has a label of that number. */
    else if (label && writer->at == IN_LINE) mistake(writer, "{%s} goes at the start of a line", code);
    writer->at = label ? AFTER_LABEL : IN_LINE;
    if (sscanf(code, "%47s %47s %47s %47s", words[0], words[1], words[2], words[3]) < 1) return 0;
    if (!strcmp(words[0], "face")) {
        put_face(writer, words[1], words[2]);
        return 0;
    }
    if (!strcmp(words[0], "duel")) {
        put_duel(writer, words[1], words[2], words[3]);
        return 1;
    }
    put(writer, "{", 1);
    for (i = 0; i < length;) {
        const int defines = i == 1 && label;
        char name[WORD_MAX];
        size_t size = 0;
        if (code[i] != ' ' && (!i || code[i - 1] == ' ') && is_place(words[0], words[1], n++)) {
            sscanf(code + i, "%47s", name);
            if (!may_go_to(name))
                mistake(writer, "{%s}: a scene goes to labels of its own, by name: {:@name} and {jump @name}", code);
        }
        if (code[i] != '@') {
            put(writer, code + i++, 1);
            continue;
        }
        for (i++; i < length && code[i] != ' '; i++) {
            if (size + 1 < sizeof name) name[size++] = code[i];
        }
        name[size] = '\0';
        put_label(writer, name, defines);
    }
    put(writer, "}", 1);
    return 0;
}

/* Text between codes; spaces after a line's labels are not the text's. */
static void write_text(Writer *writer, const char *text, size_t length)
{
    put(writer, text, length);
    if (!length) return;
    if (text[length - 1] == '\n') writer->at = LINE_START;
    else if (writer->at != AFTER_LABEL || strspn(text, " \t") < length) writer->at = IN_LINE;
}

/* The scene's lines start on the listing's fourth. */
#define HEADER "@bank dialog\n\n[%04X]\n"
#define HEADER_LINES 3

static int write_scene(Writer *writer, const char *text, size_t length)
{
    const char *end = text + length;
    char header[40];
    int i;
    snprintf(header, sizeof header, HEADER, TEXT_OWN_STORY);
    put_words(writer, header);
    writer->at = LINE_START;
    while (text < end) {
        const char *brace = memchr(text, '{', (size_t)(end - text));
        const char *close = brace ? memchr(brace, '}', (size_t)(end - brace)) : NULL;
        if (!close) break;
        write_text(writer, text, (size_t)(brace - text));
        text = close + 1;
        if (!write_code(writer, brace + 1, (size_t)(close - brace - 1))) continue;
        /* The duel is the end, whether the scene says so or not. */
        put_words(writer, "{end}");
        close = text + strspn(text, " \t");
        if (!strncmp(close, "{end}", 5)) text = close + 5;
    }
    write_text(writer, text, (size_t)(end - text));
    put(writer, "\n", 1);
    if (writer->full) Mods_Note(writer->mod, "%s is too long", writer->where);
    for (i = 0; i < writer->label_count && !writer->full; i++) {
        if (!writer->defined[i])
            mistake(writer, "it goes to @%s, and there is no {:@%s} in it", writer->labels[i], writer->labels[i]);
    }
    return !writer->full && !writer->wrong;
}

/* What the listing's compiler has to say of it. */
static void said(void *context, int line, const char *message)
{
    mistake(context, "line %d: %s", line - HEADER_LINES, message);
}

static int compile_scene(const char *mod, const char *texts, Scene *scene)
{
    static Writer writer;
    char where[WORD_MAX + 24];
    const char *text;
    size_t length = 0;
    snprintf(where, sizeof where, "story: scene %s", scene->id);
    text = texts ? item_of(texts, scene->id, &length) : NULL;
    if (!text) {
        Mods_Note(mod, "%s has no text in story/text-%s.txt or text-en.txt", where, Language_Code(Language_Current()));
        return 0;
    }
    memset(&writer, 0, sizeof writer);
    writer.mod = mod;
    writer.where = where;
    writer.scene = scene;
    if (!write_scene(&writer, text, length)) return 0;
    scene->text = Text_CompileOwnSaying(writer.out, TEXT_OWN_STORY, &scene->size, said, &writer);
    if (!scene->text) Mods_Note(mod, "%s did not compile", where);
    return scene->text && !writer.wrong;
}

static void read_folder(const char *mod, const char *directory)
{
    char path[1024], error[256];
    JsonDocument *document;
    const JsonValue *entry;
    FILE *file;
    char *texts;
    int index = 0;
    if (snprintf(path, sizeof path, "%s/story/scenes.json", directory) >= (int)sizeof path) return;
    if (!(file = fopen(path, "rb"))) return;   /* most mods tell none */
    fclose(file);
    if (!(document = Json_ParseFile(path, error, sizeof error))) {
        Mods_Note(mod, "story/scenes.json: %s", error);
        return;
    }
    texts = read_texts(directory);
    for (entry = Json_At(Json_Member(Json_Root(document), "scenes"), 0); entry; entry = Json_Next(entry), index++) {
        if (scene_count == SCENES_MAX) {
            Mods_Note(mod, "story: the campaign holds %d scenes more", SCENES_MAX);
            break;
        }
        if (!read_scene(mod, entry, index, &scenes[scene_count]) || !compile_scene(mod, texts, &scenes[scene_count]))
            continue;
        scenes[scene_count++].off = !Mods_EntryUsed(mod, entry, "story/scenes.json");
    }
    free(texts);
    Json_Free(document);
}

void Story_Clear(void)
{
    memset(scenes, 0, sizeof scenes);
    scene_count = 0;
    memset(&turns, 0, sizeof turns);
}

void Story_Build(void)
{
    int i;
    for (i = 0; i < Mods_LoadedCount(); i++) {
        const int mod = Mods_Loaded(i);
        if (Mods_Active(mod)) read_folder(Mods_Id(mod), Mods_Directory(mod));
    }
    if (Paths_UserDir()) read_folder("user", Paths_UserDir());
    if (scene_count) LOG(LOG_MODS, "story: %d scenes more in the campaign", scene_count);
}

/* A state made while the player walks, and a replay from there, go on with the
 * same scene the game would have. Without the chunk (an older state) nobody
 * has had a turn. */
void Story_State(MemoriesState *state)
{
    const MemoriesStateField field = {&turns, sizeof turns};
    if (!Memories_StateChunk(state, "story-turns", &field, 1) && Memories_StateLoading(state))
        memset(&turns, 0, sizeof turns);
}

/* --- telling them ----------------------------------------------------------- */

static int in_campaign(void) { return scene_count && (gMain_bActiveModeState & MODE_NUMBER) == MODE_CAMPAIGN; }

static int holds(const Scene *scene)
{
    int i;
    if (scene->off || (scene->once && Campaign_TestStoryFlag(scene->once))) return 0;
    for (i = 0; i < scene->set_count; i++) {
        if (!Campaign_TestStoryFlag(scene->set[i])) return 0;
    }
    for (i = 0; i < scene->clear_count; i++) {
        if (Campaign_TestStoryFlag(scene->clear[i])) return 0;
    }
    for (i = 0; i < scene->any_count && !Campaign_TestStoryFlag(scene->any[i]); i++) {
    }
    if (scene->any_count && i == scene->any_count) return 0;
    for (i = 0; i < scene->beat_count; i++) {
        if (!Duelists_RecordSlot(gDuel_awPlayerDeck, scene->beat[i])[0]) return 0;
    }
    for (i = 0; i < scene->not_beat_count; i++) {
        if (Duelists_RecordSlot(gDuel_awPlayerDeck, scene->not_beat[i])[0]) return 0;
    }
    return 1;
}

static const unsigned char *start(const Scene *scene)
{
    if (scene->once) Library_UpdateCardUsedFlag(scene->once);
    else turns.told[scene - scenes] = ++turns.tellings;
    LOG(LOG_MODS, "story: %s", scene->id);
    return scene->text;
}

/* The scene to tell with string `id`, before it or after: the first of those
 * told once, or else, of those that can be told again, the one told longest
 * ago. */
static const Scene *scene_for(int id, int follows)
{
    const Scene *again = NULL;
    int i, j;
    for (i = 0; i < scene_count; i++) {
        const Scene *scene = &scenes[i];
        for (j = 0; j < scene->string_count && scene->strings[j] != id; j++) {
        }
        if (scene->follows != follows || j == scene->string_count || !holds(scene)) continue;
        if (scene->once) return scene;
        if (!again || turns.told[i] < turns.told[again - scenes]) again = scene;
    }
    return again;
}

const unsigned char *Story_Text(int id, const unsigned char *text, const unsigned char **first)
{
    const Scene *scene = in_campaign() ? scene_for(id, 0) : NULL;
    *first = NULL;
    if (!scene) return text;
    if (scene->instead) return start(scene);
    *first = start(scene);
    return text;
}

const unsigned char *Story_After(int id)
{
    /* One after each text: the box of the one told has its number from then on. */
    const Scene *scene = in_campaign() && id != TEXT_OWN_STORY ? scene_for(id, 1) : NULL;
    return scene ? start(scene) : NULL;
}

const unsigned char *Story_AtFlag(int flag, const unsigned char *setting, int *instead)
{
    int i;
    *instead = 0;
    if (!in_campaign()) return NULL;
    /* The scene that stands there sets the flag itself, if it is to be set. */
    for (i = 0; i < scene_count; i++) {
        if (scenes[i].at_flag == flag && Text_Within(setting, scenes[i].text, scenes[i].size)) return NULL;
    }
    for (i = 0; i < scene_count; i++) {
        if (scenes[i].at_flag != flag || !holds(&scenes[i])) continue;
        *instead = scenes[i].instead;
        return start(&scenes[i]);
    }
    return NULL;
}

const unsigned char *Story_BeforeDuel(int duelist, const unsigned char *starting)
{
    int i, j;
    if (!in_campaign()) return NULL;
    /* A scene that starts one itself has told what there was to tell. */
    for (i = 0; i < scene_count; i++) {
        if (Text_Within(starting, scenes[i].text, scenes[i].size)) return NULL;
    }
    for (i = 0; i < scene_count; i++) {
        for (j = 0; j < scenes[i].at_duel_count && scenes[i].at_duel[j] != duelist; j++) {
        }
        if (j < scenes[i].at_duel_count && holds(&scenes[i])) return start(&scenes[i]);
    }
    return NULL;
}

int Story_HasDuel(int duelist)
{
    int i, j;
    for (i = 0; i < scene_count; i++) {
        for (j = 0; j < scenes[i].duel_count; j++) {
            if (scenes[i].duels[j] == duelist) return 1;
        }
    }
    return 0;
}

/* The number of the mod's scene goes in the high byte of the scenes after the
 * duel: the game's memory, so a state made during the duel has it. */
void Story_DuelStarts(void)
{
    const unsigned back = gDuel_awCampaignSceneByOutcome[0], told = gDuel_awCampaignSceneByOutcome[1];
    unsigned scene;
    if (back != STORY_BACK_HERE && back != STORY_BACK_TO_SHOP) return;
    /* A story that has been to no shop yet has none to go back to. */
    scene = back == STORY_BACK_TO_SHOP ? gScript_SavePromptSceneOperand & 0xFFu : 0;
    if (!scene) scene = gCampaignSceneIndex;
    gDuel_awCampaignSceneByOutcome[0] = gDuel_awCampaignSceneByOutcome[1] = (u16)(told << 8 | scene);
}

static const Scene *scene_of_duel(void)
{
    const int told = gDuel_awCampaignSceneByOutcome[0] >> 8;
    return gDuel_bPostDuelMainMode == MODE_CAMPAIGN && told >= 1 && told <= scene_count ? &scenes[told - 1] : NULL;
}

int Story_HadDuel(void) { return scene_of_duel() != NULL; }

void Story_AfterDuel(void)
{
    const Scene *scene = scene_of_duel();
    unsigned short *record;
    if (!scene) return;
    /* The Free Duel screen counts its own duels; the campaign counts none. */
    record = Duelists_RecordSlot(gDuel_awPlayerDeck, gDuel_bOpponentID) + (gDuel_bPlayerLost != 0);
    if (*record < Tables_FreeDuelRecordCap()) ++*record;
    if (!gDuel_bPlayerLost) {
        if (scene->won) Library_UpdateCardUsedFlag(scene->won);
    } else if (!scene->again) {
        gMain_bActiveModeState = MODE_GAME_OVER;
        gMain_bReturnMode = MODE_GAME_OVER;
    }
}
