/* The iPhone's system part (src/pc/platform/ios.c) on a desktop: what it does
 * with the answers of the system's own screens, which are given here
 * (ios_ui.h), over a real folder. Its first run with a disc image that is and
 * one that is not; mods, replays and saves taken in; what may be shared; the
 * start's folders, log and environment; a restart. tools/pc/test_ios_system.py
 * builds it, with SDL's headers alone. */
#define _GNU_SOURCE
#include "pc/platform/ios_ui.h"
#include "pc/platform/platform.h"
#include "pc/platform/game_files.h"
#include "pc/platform/paths.h"
#include "pc/debug/replay_list.h"
#include "pc/saves/save_slots.h"
#include "pc/text/language.h"
#include "pc/text/ui_text.h"
#include "scratch.h"
#include <SDL3/SDL.h>
#include <assert.h>
#include <dirent.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <unistd.h>

int Memories_IosMain(int argc, char **argv);

static char root[SCRATCH_MAX], documents[1100], inbox[1100];

/* --- the system, as this test has it ------------------------------------- */

static int on_host;      /* inside Memories_OnHostStack */
static int host_wanted;  /* the calls come from the game's stack: UIKit only through it */
void Memories_OnHostStack(void (*function)(void *), void *argument)
{
    on_host++;
    function(argument);
    on_host--;
}

/* The picker: each time it opens, the next answer of the list. */
typedef struct { int state; const char *path, *name, *why; } Answer;
static const Answer *answers;
static int answer_count, opened, given = -1, waits, refuse_to_open;
static char backups[8][1200], shared[1200], subject[200];
static int backup_count, cleared, polls, quit_at_poll = -1;

int IosUi_Documents(char *path, size_t size) { return snprintf(path, size, "%s", documents) < (int)size; }
int IosUi_KeepOutOfBackups(const char *path)
{
    struct stat seen;
    assert(!stat(path, &seen) && backup_count < 8);
    snprintf(backups[backup_count++], sizeof(backups[0]), "%s", path);
    return 1;
}
int IosUi_PickFile(char *why, size_t why_size)
{
    assert(!host_wanted || on_host);
    if (refuse_to_open) {
        snprintf(why, why_size, "The game is not on the screen.");
        return 0;
    }
    assert(opened < answer_count); /* no more welcomes than the test has answers for */
    given = opened++;
    waits = 3; /* it is up for a while */
    return 1;
}
int IosUi_PickAnswered(void)
{
    if (given < 0 || answers[given].state == IOS_PICK_OPEN) return 0;
    if (waits) {
        waits--;
        return 0;
    }
    return 1;
}
int IosUi_PickedFile(char *path, size_t size, char *name, size_t name_size, char *why, size_t why_size)
{
    const Answer *answer = &answers[given];
    assert((!host_wanted || on_host) && !waits);
    given = -1;
    if (answer->path) snprintf(path, size, "%s", answer->path);
    if (answer->name) snprintf(name, name_size, "%s", answer->name);
    if (answer->why) snprintf(why, why_size, "%s", answer->why);
    return answer->state;
}
void IosUi_ClearPicked(void) { cleared++; }
int IosUi_ShareFile(const char *path, const char *about, char *why, size_t why_size)
{
    assert(!host_wanted || on_host);
    if (access(path, F_OK)) {
        snprintf(why, why_size, "The file is not there any more.");
        return 0;
    }
    snprintf(shared, sizeof(shared), "%s", path);
    snprintf(subject, sizeof(subject), "%s", about);
    return 1;
}

static int boxes, press[8], errors;
static char error_title[200], error_text[1200], box_title[200], hints[400];
bool SDLCALL SDL_InitSubSystem(SDL_InitFlags flags) { return flags == SDL_INIT_VIDEO; }
void SDLCALL SDL_QuitSubSystem(SDL_InitFlags flags) { (void)flags; }
bool SDLCALL SDL_ShowMessageBox(const SDL_MessageBoxData *data, int *button)
{
    assert(boxes < 8 && data->title[0] && data->message[0] && data->numbuttons > 0);
    snprintf(box_title, sizeof(box_title), "%s", data->title);
    *button = press[boxes++];
    return true;
}
bool SDLCALL SDL_PollEvent(SDL_Event *event)
{
    if (polls++ != quit_at_poll) return false;
    event->type = SDL_EVENT_QUIT;
    return true;
}
void SDLCALL SDL_Delay(Uint32 ms) { (void)ms; }
const char *SDLCALL SDL_GetError(void) { return "SDL's reason"; }
bool SDLCALL SDL_SetHint(const char *name, const char *value)
{
    size_t used = strlen(hints);
    snprintf(hints + used, sizeof(hints) - used, "%s=%s;", name, value);
    return true;
}

/* --- the rest of the game ------------------------------------------------- */

void Platform_ShowError(const char *title, const char *message)
{
    errors++;
    snprintf(error_title, sizeof(error_title), "%s", title);
    snprintf(error_text, sizeof(error_text), "%s", message);
}
static int stopped_jobs, before_restart, left_word, quits, unattended, cleanups;
void ModsWindow_StopJobs(void) { stopped_jobs++; }
void Recorder_BeforeRestart(void) { before_restart++; }
void Launch_BeforeRestart(void) { left_word++; }
int Launch_Unattended(void) { return unattended; }
void Platform_RequestQuit(void) { quits++; }
void LibEtc_ExitIfQuit(void)
{
    assert(quits == 1 && stopped_jobs == 1 && before_restart == 1 && left_word == 1);
    exit(10 + boxes);
}
const char *Memories_GuestMapError(void) { return "map 2 MB"; }
static char mods[1100];
int Mods_InstallDirectory(char *out, size_t size)
{
    return Paths_MakeDirs(mods) || snprintf(out, size, "%s", mods) >= (int)size ? -1 : 0;
}
void Mods_ImportCleanup(const char *folder) { cleanups += !strcmp(folder, mods); }
static int no_name;
int ReplayList_ReceivedName(const char *display, char *path, size_t size, char *partial, size_t partial_size)
{
    char folder[1100];
    if (no_name) return -1;
    snprintf(folder, sizeof(folder), "%s/replays/received", documents);
    assert(!Paths_MakeDirs(folder));
    snprintf(path, size, "%s/%s", folder, display && *display ? display : "received.yfmreplay");
    snprintf(partial, partial_size, "%s.part", path);
    return 0;
}

/* The game's own main, for the start's test: it finds what the start prepared. */
int Memories_Main(int argc, char **argv)
{
    char path[1300], line[200];
    struct stat seen;
    FILE *file;
    assert(argc == 1 && argv[0] && !argv[1]);
    assert(!strcmp(getenv("MEMORIES_USER_DIR"), documents) && !strcmp(Paths_UserDir(), documents));
    assert(!strcmp(getenv("MEMORIES_FULLSCREEN"), "1") && !strcmp(getenv("MEMORIES_NO_MONITOR"), "1"));
    assert(!strcmp(getenv("MEMORIES_NO_UPDATE_CHECK"), "1"));
    assert(!strcmp(getenv("MEMORIES_SCALE_AT"), "a=b c") && !getenv("NOT_SET") && !getenv("#NOT_SET"));
    assert(strstr(hints, "ORIENTATIONS=LandscapeLeft LandscapeRight;") && strstr(hints, "HOME_INDICATOR=2;"));
    assert(cleared == 1);
    snprintf(path, sizeof(path), "%s/game", documents);
    assert(!stat(path, &seen) && S_ISDIR(seen.st_mode));
    /* game/, cache/ and the image in the folder itself are no backup's; what else is in it stays in them. */
    assert(backup_count == 3 && !strcmp(backups[0], path) && strstr(backups[1], "/cache"));
    assert(strstr(backups[2], "/My Disc.BIN"));
    printf("said by the game\n");
    fprintf(stderr, "reported by the game\n");
    fflush(NULL);
    snprintf(path, sizeof(path), "%s/log-before.txt", documents);
    file = fopen(path, "r");
    assert(file && fgets(line, sizeof(line), file) && !strcmp(line, "the last start's\n"));
    fclose(file);
    return 7;
}

/* --- files ---------------------------------------------------------------- */

static void little(unsigned char *p, unsigned value)
{
    p[0] = (unsigned char)value, p[1] = (unsigned char)(value >> 8);
    p[2] = (unsigned char)(value >> 16), p[3] = (unsigned char)(value >> 24);
}

/* As tests/pc/game_files_test.c's: an ISO root and a two-sector program, named as the USA disc's or not. */
static void make_disc(const char *path, const char *program)
{
    FILE *file = fopen(path, "wb");
    int sector;
    assert(file);
    for (sector = 0; sector < 23; sector++) {
        unsigned char raw[2352] = {0}, *data = raw + 24;
        if (sector == 16) {
            data[0] = 1;
            memcpy(data + 1, "CD001", 5);
            little(data + 158, 20);
            little(data + 166, 2048);
        } else if (sector == 20) {
            data[0] = 46;
            little(data + 2, 21);
            little(data + 10, 4096);
            data[32] = 13;
            memcpy(data + 33, program, 13);
        } else if (sector == 21) {
            memcpy(data, "PS-X EXE", 8);
        }
        assert(fwrite(raw, 1, sizeof(raw), file) == sizeof(raw));
    }
    assert(!fclose(file));
}

static void make_file(const char *path, const char *start, size_t size)
{
    FILE *file = fopen(path, "wb");
    size_t length = strlen(start), i;
    assert(file && length <= size);
    assert(fwrite(start, 1, length, file) == length);
    for (i = length; i < size; i++) fputc((int)(i & 0xFF), file);
    assert(!fclose(file));
}

static void make_text(const char *path, const char *text) { make_file(path, text, strlen(text)); }

static long long size_of(const char *path)
{
    struct stat seen;
    return stat(path, &seen) ? -1 : (long long)seen.st_size;
}

static const char *in_inbox(const char *name)
{
    static char paths[4][1300];
    static int next;
    char *path = paths[next++ % 4];
    snprintf(path, sizeof(paths[0]), "%s/%s", inbox, name);
    return path;
}

static int inbox_files(void)
{
    DIR *folder = opendir(inbox);
    struct dirent *entry;
    int count = 0;
    assert(folder);
    while ((entry = readdir(folder)) != NULL) count += entry->d_name[0] != '.';
    closedir(folder);
    return count;
}

static void expect(const Answer *list, int count)
{
    answers = list;
    answer_count = count;
    opened = boxes = errors = backup_count = polls = 0;
    given = quit_at_poll = -1;
    error_title[0] = error_text[0] = '\0';
}

/* --- the tests ------------------------------------------------------------ */

/* The player leaves: at the welcome, without a picker, or the app ends while the picker is up. */
static void test_disc_quit(void)
{
    static const Answer never[] = {{IOS_PICK_OPEN, NULL, NULL, NULL}};
    char path[1024], why[1024] = "";
    int i;
    for (i = 0; i < 8; i++) press[i] = 1;
    expect(NULL, 0);
    press[0] = 0;
    assert(!GameFiles_Setup(why, sizeof(why)) && boxes == 1 && !opened && !errors);
    press[0] = 1;
    expect(never, 1);
    quit_at_poll = 5;
    assert(!Platform_SelectDisc(path, sizeof(path), why, sizeof(why)) && opened == 1 && boxes == 1);
}

/* Backed out, a failure, a wrong file, another region's disc, then the disc: each says so and the welcome comes back;
 * nothing chosen is left behind, and the disc is moved, not copied. */
static void test_disc_chosen(void)
{
    char why[1024] = "", image[1200], saved[1200], line[1200] = "";
    const char *cue = in_inbox("disc.cue"), *european = in_inbox("eu.bin"), *disc = in_inbox("Forbidden (USA).bin");
    const Answer list[] = {{IOS_PICK_NONE, NULL, NULL, NULL},
                           {IOS_PICK_FAILED, NULL, NULL, "The chosen file's address is too long."},
                           {IOS_PICK_CHOSEN, cue, "disc.cue", NULL},
                           {IOS_PICK_CHOSEN, european, "eu.bin", NULL},
                           {IOS_PICK_CHOSEN, disc, "Forbidden (USA).bin", NULL}};
    struct stat before, after;
    FILE *file;
    make_text(cue, "FILE \"disc.bin\" BINARY\n");
    make_disc(european, "SLES_039.47;1");
    make_disc(disc, "SLUS_014.11;1");
    assert(!stat(disc, &before));
    snprintf(image, sizeof(image), "%s/game/rpg-yfm.bin", documents);
    expect(list, 5);
    assert(GameFiles_Setup(why, sizeof(why)) == 1);
    assert(opened == 5 && boxes == 5 && errors == 3);
    assert(!strcmp(error_title, "Unable to use this ROM") && strstr(error_text, "SLES-03947"));
    assert(!inbox_files());
    assert(!stat(image, &after) && after.st_ino == before.st_ino && after.st_size == before.st_size);
    assert(!strcmp(GameFiles_Disc(why, sizeof(why)), image));
    assert(backup_count == 1 && !strcmp(backups[0], image));
    /* remembered, as on the desktop */
    snprintf(saved, sizeof(saved), "%s/disc-path.txt", documents);
    file = fopen(saved, "r");
    assert(file && fgets(line, sizeof(line), file) && !strcmp(line, image));
    fclose(file);
}

/* No picker at all: said, and no loop. */
static void test_disc_no_picker(void)
{
    char path[1024], why[1024] = "";
    expect(NULL, 0);
    refuse_to_open = 1;
    assert(Platform_SelectDisc(path, sizeof(path), why, sizeof(why)) == -1);
    assert(!strcmp(why, "Could not open the file picker: The game is not on the screen."));
    refuse_to_open = 0;
}

static int pick_mod(char *why, size_t why_size)
{
    int answer, frames = 0;
    assert(!Platform_PickModZip(why, why_size));
    assert(!Platform_PickModZip(why, why_size)); /* asked again while it is up: still the one */
    while (!(answer = Platform_PickedModZip(why, why_size))) assert(++frames < 100);
    return answer;
}

static void test_mods(void)
{
    char path[1300], why[600] = "";
    const char *zip = in_inbox("my mod.zip"), *text = in_inbox("notes.txt"), *empty = in_inbox("empty.zip");
    const Answer list[] = {{IOS_PICK_NONE, NULL, NULL, NULL}, {IOS_PICK_CHOSEN, zip, "my mod.zip", NULL},
                           {IOS_PICK_CHOSEN, text, "notes.txt", NULL}, {IOS_PICK_CHOSEN, empty, "empty.zip", NULL}};
    unsigned done, total;
    int cancel = 0;
    make_file(zip, "PK\003\004", 300000);
    make_file(text, "not one", 100);
    make_text(empty, "");
    expect(list, 4);
    assert(pick_mod(why, sizeof(why)) == -1);
    assert(pick_mod(why, sizeof(why)) == 1);
    done = total = 0;
    assert(Platform_FetchModZip(path, sizeof(path), why, sizeof(why), &done, &total, &cancel) == 1);
    assert(done == 300000 && total == 300000 && size_of(path) == 300000 && size_of(zip) == -1 && cleanups == 1);
    assert(strstr(path, "/mods/.incoming.zip"));
    remove(path);
    assert(pick_mod(why, sizeof(why)) == 1);
    assert(!Platform_FetchModZip(path, sizeof(path), why, sizeof(why), &done, &total, &cancel));
    assert(!strcmp(why, "That file is not a .zip.") && size_of(path) == -1 && size_of(text) == -1);
    assert(pick_mod(why, sizeof(why)) == 1);
    assert(!Platform_FetchModZip(path, sizeof(path), why, sizeof(why), &done, &total, &cancel));
    assert(!strcmp(why, "That file is empty.") && !inbox_files());
    /* A test's own file is copied and stays; stopped, its copy goes. */
    make_file(zip, "PK\003\004", 200000);
    assert(!setenv("MEMORIES_IMPORT_ZIP", zip, 1));
    expect(NULL, 0);
    assert(pick_mod(why, sizeof(why)) == 1);
    done = total = 0;
    assert(Platform_FetchModZip(path, sizeof(path), why, sizeof(why), &done, &total, &cancel) == 1);
    assert(done == 200000 && total == 200000 && size_of(path) == 200000 && size_of(zip) == 200000);
    remove(path);
    assert(pick_mod(why, sizeof(why)) == 1);
    cancel = 1;
    assert(!Platform_FetchModZip(path, sizeof(path), why, sizeof(why), &done, &total, &cancel));
    assert(!strcmp(why, "Cancelled.") && size_of(path) == -1 && size_of(zip) == 200000);
    remove(zip);
    assert(!unsetenv("MEMORIES_IMPORT_ZIP"));
    /* opened with the game: never here */
    assert(!Platform_OpenedModWaiting() && !Platform_TakeOpenedMod(why, sizeof(why)));
}

static int chosen_replay(char *path, size_t size, char *why, size_t why_size)
{
    int answer, frames = 0;
    unsigned done = 1, total = 1;
    Platform_ChooseReplay();
    Platform_ChooseReplay(); /* the picker is up already */
    while (!(answer = Platform_ChosenReplay(path, size, why, why_size))) {
        assert(++frames < 100 && !Platform_ReplayCopying(&done, &total));
    }
    assert(!Platform_ReplayPending() && !Platform_ChosenReplay(path, size, why, why_size));
    return answer;
}

static void test_replays(void)
{
    char path[1300], why[600] = "", handed[1300];
    const char *good = in_inbox("duel.yfmreplay"), *huge = in_inbox("huge.zip"), *bad = in_inbox("bad.txt");
    const Answer list[] = {{IOS_PICK_NONE, NULL, NULL, NULL}, {IOS_PICK_CHOSEN, good, "duel.yfmreplay", NULL},
                           {IOS_PICK_CHOSEN, huge, "huge.zip", NULL}, {IOS_PICK_CHOSEN, bad, "bad.txt", NULL},
                           {IOS_PICK_CHOSEN, good, "duel.yfmreplay", NULL}};
    make_file(good, "PK\003\004", 5000);
    make_file(huge, "PK\003\004", 8);
    assert(!truncate(huge, (off_t)REPLAY_RECEIVED_BYTES + 1));
    make_file(bad, "text", 10);
    expect(list, 5);
    assert(chosen_replay(path, sizeof(path), why, sizeof(why)) == -1);
    assert(chosen_replay(path, sizeof(path), why, sizeof(why)) == 1);
    assert(strstr(path, "/replays/received/duel.yfmreplay") && size_of(path) == 5000);
    assert(chosen_replay(path, sizeof(path), why, sizeof(why)) == -2);
    assert(!strcmp(why, "That file is too large for a replay (more than 64 MB)."));
    assert(chosen_replay(path, sizeof(path), why, sizeof(why)) == -2 && !strcmp(why, "That file is not a .zip."));
    assert(!inbox_files());
    make_file(good, "PK\003\004", 5000);
    no_name = 1;
    assert(chosen_replay(path, sizeof(path), why, sizeof(why)) == -2 && !inbox_files());
    no_name = 0;
    /* One picker at a time: a mod asked for while a replay's is up. */
    {
        static const Answer open[] = {{IOS_PICK_OPEN, NULL, NULL, NULL}};
        expect(open, 1);
        Platform_ChooseReplay();
        assert(Platform_PickModZip(why, sizeof(why)) == -1 && opened == 1);
        assert(!Platform_PickedModZip(why, sizeof(why))); /* the answer is not a mod's */
        answers = list; /* given up */
        waits = 0;
        assert(Platform_ReplayPending() && Platform_ChosenReplay(path, sizeof(path), why, sizeof(why)) == -1);
    }
    /* No picker: the reason comes with the next question, once. */
    expect(NULL, 0);
    refuse_to_open = 1;
    Platform_ChooseReplay();
    refuse_to_open = 0;
    assert(Platform_ReplayPending() && Platform_ChosenReplay(path, sizeof(path), why, sizeof(why)) == -2);
    assert(!strcmp(why, "Could not open the file picker: The game is not on the screen.") && !Platform_ReplayPending());
    /* The Mods import's file that was a replay. */
    snprintf(handed, sizeof(handed), "%s/.incoming.zip", mods);
    make_file(handed, "PK\003\004", 700);
    assert(Platform_ReceiveReplayFile(handed, why, sizeof(why)) == 1 && Platform_ReplayPending());
    assert(size_of(handed) == -1);
    make_file(handed, "PK\003\004", 700);
    assert(!Platform_ReceiveReplayFile(handed, why, sizeof(why))); /* the first is not taken yet */
    remove(handed);
    assert(Platform_ChosenReplay(path, sizeof(path), why, sizeof(why)) == 1);
    assert(strstr(path, "/replays/received/received.yfmreplay") && size_of(path) == 700);
    assert(!Platform_OpenedReplayWaiting() && !Platform_TakeOpenedReplay(why, sizeof(why)));
}

static int chosen_saves(char *path, size_t size, char *why, size_t why_size)
{
    int answer, frames = 0;
    Platform_ChooseSavesImport();
    while (!(answer = Platform_ChosenSavesImport(path, size, why, why_size))) assert(++frames < 100);
    return answer;
}

static void test_saves(void)
{
    char path[1300], why[600] = "";
    const char *saves = in_inbox("my.yfmsaves"), *card = in_inbox("card.mcr"), *film = in_inbox("film.mov");
    const Answer list[] = {{IOS_PICK_CHOSEN, saves, "my.yfmsaves", NULL}, {IOS_PICK_CHOSEN, card, "card.mcr", NULL},
                           {IOS_PICK_CHOSEN, film, "film.mov", NULL}, {IOS_PICK_NONE, NULL, NULL, NULL}};
    make_file(saves, "PK\003\004", 3000000);
    make_file(card, "MC", 131072);
    make_file(film, "film", SAVE_SLOT_CARD_MAX + 1);
    expect(list, 4);
    assert(chosen_saves(path, sizeof(path), why, sizeof(why)) == 1);
    assert(strstr(path, "/imports/incoming.yfmsaves") && size_of(path) == 3000000);
    assert(chosen_saves(path, sizeof(path), why, sizeof(why)) == 1 && size_of(path) == 131072); /* over the first */
    assert(chosen_saves(path, sizeof(path), why, sizeof(why)) == -2);
    assert(!strcmp(why, "That file is too large to be a saves file."));
    assert(chosen_saves(path, sizeof(path), why, sizeof(why)) == -1 && !inbox_files());
    refuse_to_open = 1;
    assert(chosen_saves(path, sizeof(path), why, sizeof(why)) == -2 && strstr(why, "The game is not on the screen."));
    refuse_to_open = 0;
    assert(!Platform_ChosenSavesImport(path, sizeof(path), why, sizeof(why)));
}

static void test_share(void)
{
    char path[1300], why[600] = "", saved[10];
    snprintf(path, sizeof(path), "%s/replays/received/duel.yfmreplay", documents);
    assert(Phone_ShareFile(path, "application/zip", "a replay", why, sizeof(why)) == 1);
    assert(!strcmp(shared, path) && !strcmp(subject, "a replay"));
    snprintf(path, sizeof(path), "%s/exports/gone.yfmsaves", documents);
    assert(!Phone_ShareFile(path, "", "saves", why, sizeof(why)) && !strcmp(why, "The file is not there any more."));
    shared[0] = '\0';
    snprintf(path, sizeof(path), "%s/game/rpg-yfm.bin", documents);
    assert(!Phone_ShareFile(path, "", "the disc", why, sizeof(why)) && !shared[0]); /* never the player's disc */
    snprintf(path, sizeof(path), "%s/replays/../game/rpg-yfm.bin", documents);
    assert(!Phone_ShareFile(path, "", "the disc", why, sizeof(why)) && !shared[0]);
    assert(!Phone_ShareFile("/etc/hosts", "", "another's", why, sizeof(why)) && !shared[0]);
    assert(!Phone_DownloadsOffered() && !Phone_SaveToDownloads(path, "", saved, sizeof(saved), why, sizeof(why)));
}

/* Parents the sandbox refuses: only the last folder's answer counts (paths.c). */
static void test_folders(void)
{
    char path[1300];
    snprintf(path, sizeof(path), "%s/a/b/c", documents);
    assert(!Paths_MakeDirs(path) && size_of(path) >= 0);
    snprintf(path, sizeof(path), "%s/disc-path.txt/under-a-file", documents);
    assert(Paths_MakeDirs(path));
}

/* The start and a restart, each in a process of its own: both end it. */
static int run_apart(void (*body)(void))
{
    int status;
    pid_t child;
    fflush(NULL);
    child = fork();
    assert(child >= 0);
    if (!child) {
        body();
        _exit(99);
    }
    assert(waitpid(child, &status, 0) == child && WIFEXITED(status));
    return WEXITSTATUS(status);
}

static void start(void)
{
    char *args[] = {(char *)"app", NULL};
    backup_count = 0;
    Memories_IosMain(1, args);
}

static void test_start(void)
{
    char path[1300], text[2000] = "";
    FILE *file;
    size_t length;
    snprintf(path, sizeof(path), "%s/log.txt", documents);
    make_text(path, "the last start's\n");
    snprintf(path, sizeof(path), "%s/My Disc.BIN", documents);
    make_text(path, "any");
    snprintf(path, sizeof(path), "%s/environment.txt", documents);
    make_text(path, "# a comment\r\n#NOT_SET=1\nMEMORIES_SCALE_AT=a=b c\r\nno equals\n=NOT_SET\n");
    assert(run_apart(start) == 7); /* the game's own status */
    remove(path);
    snprintf(path, sizeof(path), "%s/log.txt", documents);
    file = fopen(path, "r");
    assert(file);
    length = fread(text, 1, sizeof(text) - 1, file);
    text[length] = '\0';
    fclose(file);
    assert(strstr(text, "said by the game\n") && strstr(text, "reported by the game\n"));
    assert(strstr(text, "environment.txt: MEMORIES_SCALE_AT=a=b c\n") && strstr(text, "iOS, user folder "));
}

static void restart(void) { Platform_RestartGame(); }

static void test_restart(void)
{
    expect(NULL, 0);
    press[0] = 0;
    assert(run_apart(restart) == 11); /* the notice, then the end */
    unattended = 1;
    assert(run_apart(restart) == 10); /* a script's: no notice */
    unattended = 0;
}

int main(void)
{
    char why[600];
    unsetenv("MEMORIES_HEADLESS");
    unsetenv("MEMORIES_DISC");
    unsetenv("MEMORIES_IMPORT_ZIP");
    assert(scratch_dir(root, sizeof(root), "memories-ios") && !chdir(root));
    snprintf(documents, sizeof(documents), "%s/Documents", root);
    snprintf(inbox, sizeof(inbox), "%s/tmp-Inbox", root);
    snprintf(mods, sizeof(mods), "%s/mods", documents);
    assert(!mkdir(documents, 0777) && !mkdir(inbox, 0777));
    assert(!setenv("MEMORIES_USER_DIR", documents, 1) && !setenv("MEMORIES_PROGRAM_DIR", root, 1));
    test_disc_quit();
    test_disc_no_picker();
    test_disc_chosen();
    host_wanted = 1; /* the game runs from here on */
    test_mods();
    test_replays();
    test_saves();
    test_share();
    test_folders();
    test_start();
    test_restart();
    assert(!Platform_HasDesktopGL() && !Platform_HdNet());
    assert(Platform_GuestMemoryHelp(why, sizeof(why)) == 1 && strstr(why, "map 2 MB"));
    printf("iPhone: the disc's first run, mods, replays, saves, sharing, folders, the start and a restart passed\n");
    return 0;
}
