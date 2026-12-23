/* iPhone and iPad: the thin layer the port needs there, as android.c is
 * Android's and win32.c Windows' (notes/iphone.md). Everything else is the
 * shared code: the translated guest, the cooperative clock, SDL's window
 * (sdl.c). What is a phone's in it is asked for with MEMORIES_PHONE, what is
 * this system's alone with MEMORIES_IOS (compat/ios/ios_compat.h).
 *
 * The system's own screens (the file picker, the share sheet) and the
 * program's entry are ios_ui.m's, in Objective-C; here is what is done with
 * them, in plain C, so that a desktop's test can run it (tests/pc/ios_test.c).
 *
 * - The player's folder is the app's Documents folder, which the Files app
 *   shows as the game's own under "On My iPhone", and a computer's iTunes or
 *   Apple Devices under file sharing: the saves, the mods, the replays and the
 *   disc image are all in it. A first run copies there the image the player
 *   chooses (Platform_SelectDisc); one that they put there themselves, in
 *   game/ or in the folder itself, is found too (game_files.c).
 * - The build's own files (buildid, symbols/, the shipped mods, languages/)
 *   are beside the program in the app's bundle, which nothing can write to.
 * - A chosen file comes as a copy the system made for the app, in its
 *   temporary folder: it is moved into place, not copied again, and a disc
 *   image takes its room once.
 * - An app cannot start a program, itself neither: a restart
 *   (Platform_RestartGame) asks the player to open the game again and ends it.
 *   For the same reason there is no crash monitor process: the game's own
 *   handler writes the report, into reports/ in the player's folder.
 * - No code is made or loaded at run time: the code mods are the ones built
 *   into the program (object_loader.c, built_in_mods.h).
 * - Standard output and error go to log.txt in the player's folder, since
 *   nothing on the phone shows them. */
#ifdef MEMORIES_IOS
#include "pc/compat/fs.h"
#include "platform.h"
#include "game_files.h"
#include "ios_ui.h"
#include "launch.h"
#include "mods_window.h"
#include "paths.h"
#include "pc/debug/recorder.h"
#include "pc/debug/replay_list.h"
#include "pc/guest/image.h"
#include "pc/guest/state.h"
#include "pc/mods/import.h"
#include "pc/mods/mods.h"
#include "pc/saves/save_slots.h"
#include "pc/saves/save_transfer.h"
#include "pc/text/ui_text.h"
#include <SDL3/SDL.h>
#include <dirent.h>
#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <sys/statvfs.h>
#include <unistd.h>

#define TITLE "Yu-Gi-Oh! Forbidden Memories"

int Memories_Main(int argc, char **argv); /* guest/main.c */
int Memories_IosMain(int argc, char **argv);

/* --- a chosen file ----------------------------------------------------- */

/* One picker at a time, and who asked for it: an answer is only theirs. */
enum { ASKER_NONE, ASKER_DISC, ASKER_MOD, ASKER_REPLAY, ASKER_SAVES };
static int asker;

typedef struct {
    char path[1200];
    char name[256]; /* the file's own, as the player sees it */
    int copy;       /* the system's copy, the app's to move or remove; not a file a test names */
} Chosen;

/* UIKit is the main thread's own: from its stack, never the game's (state.h). */
typedef struct {
    int what, result;
    Chosen *chosen;
    const char *path, *subject;
    char *why;
    size_t why_size;
} UiCall;
enum { UI_PICK, UI_PICKED, UI_SHARE };

static void ui_on_host(void *argument)
{
    UiCall *call = argument;
    if (call->what == UI_PICK)
        call->result = IosUi_PickFile(call->why, call->why_size);
    else if (call->what == UI_SHARE)
        call->result = IosUi_ShareFile(call->path, call->subject, call->why, call->why_size);
    else
        call->result = IosUi_PickedFile(call->chosen->path, sizeof(call->chosen->path), call->chosen->name,
                                        sizeof(call->chosen->name), call->why, call->why_size);
}

/* The picker opened for `who`: 1, or 0 with why. */
static int open_picker(int who, char *why, size_t why_size)
{
    UiCall call = {UI_PICK, 0, NULL, NULL, NULL, why, why_size};
    if (asker != ASKER_NONE) {
        snprintf(why, why_size, "Another file is being chosen.");
        return 0;
    }
    Memories_OnHostStack(ui_on_host, &call);
    if (call.result) asker = who;
    return call.result;
}

/* The picker's answer to `who`, in Platform_PickedModZip's terms: 0 while there is none, 1 with the file, -1 when none
 * was chosen, -2 with why. */
static int picked(int who, Chosen *chosen, char *why, size_t why_size)
{
    char reason[400] = "";
    UiCall call = {UI_PICKED, 0, chosen, NULL, NULL, reason, sizeof(reason)};
    if (asker != who || !IosUi_PickAnswered()) return 0;
    memset(chosen, 0, sizeof(*chosen));
    Memories_OnHostStack(ui_on_host, &call);
    if (call.result == IOS_PICK_OPEN) return 0;
    asker = ASKER_NONE;
    if (call.result == IOS_PICK_CHOSEN) {
        chosen->copy = 1;
        fprintf(stderr, "memories-pc: a file was chosen (%u characters)\n", (unsigned)strlen(chosen->path));
        return 1;
    }
    if (call.result == IOS_PICK_FAILED) {
        snprintf(why, why_size, Ui_Text("The file picker gave back no file.\n\n%s"), Ui_Text(reason));
        return -2;
    }
    return -1;
}

static void drop(const Chosen *chosen)
{
    if (chosen->copy && chosen->path[0]) remove(chosen->path);
}

/* What a file is taken in as: `path` in `folder` is its place, `most` bytes the most one that starts as a .zip does
 * may have and `most_other` any other kind (0: only a .zip is taken); `too_big` says so. `what` and `where` name them in
 * the reasons ("the .zip", "the mods folder"), in English: they are put in the player's language here. */
typedef struct {
    const char *path, *folder;
    unsigned long long most, most_other;
    const char *too_big, *what, *where;
} Place;

/* The chosen file copied, where it cannot be moved: a file that is not the app's copy, or a place on another volume.
 * *done grows by the bytes copied and a nonzero *cancel stops it (atomics; both may be NULL). */
static int copy_file(const char *from, const Place *place, unsigned long long size, char *why, size_t why_size,
                     unsigned *done, const int *cancel)
{
    static const int never = 0;
    enum { BLOCK = 1 << 16 };
    char *block = malloc(BLOCK);
    FILE *in = fopen(from, "rb"), *out = NULL;
    struct statvfs space;
    size_t got;
    int ok = 0;
    if (!cancel) cancel = &never;
    if (!block || !in) {
        snprintf(why, why_size, Ui_Text("Could not read that file: %s"), strerror(errno));
    } else if (!statvfs(place->folder, &space) &&
               (unsigned long long)space.f_bavail * space.f_frsize < size + (16 << 20)) {
        snprintf(why, why_size, Ui_Text("There is not enough free space to copy %s: it needs %lld MB, and %lld MB are free."),
                 Ui_Text(place->what), (long long)(size >> 20) + 1,
                 (long long)((unsigned long long)space.f_bavail * space.f_frsize >> 20));
    } else if (!(out = fopen(place->path, "wb"))) {
        snprintf(why, why_size, Ui_Text("Could not write in %s: %s."), Ui_Text(place->where), strerror(errno));
    } else {
        ok = 1;
        while (ok && (got = fread(block, 1, BLOCK, in)) > 0) {
            if (__atomic_load_n(cancel, __ATOMIC_ACQUIRE)) {
                snprintf(why, why_size, "Cancelled.");
                ok = 0;
            } else if (fwrite(block, 1, got, out) != got) {
                snprintf(why, why_size, Ui_Text("Could not copy %s into %s: %s."), Ui_Text(place->what),
                         Ui_Text(place->where), strerror(errno));
                ok = 0;
            } else if (done) {
                __atomic_add_fetch(done, (unsigned)got, __ATOMIC_RELEASE);
            }
        }
        if (ok && ferror(in)) {
            snprintf(why, why_size, Ui_Text("Could not read that file: %s"), strerror(errno));
            ok = 0;
        }
    }
    if (in) fclose(in);
    if (out && fclose(out) && ok) {
        snprintf(why, why_size, Ui_Text("Could not copy %s into %s: %s."), Ui_Text(place->what), Ui_Text(place->where),
                 strerror(errno));
        ok = 0;
    }
    free(block);
    if (out && !ok) remove(place->path);
    return ok;
}

/* The chosen file looked at and put in its place: 1; or 0 with why, and nothing left of it. */
static int take_in(const Chosen *chosen, const Place *place, char *why, size_t why_size, unsigned *done, unsigned *total,
                   const int *cancel)
{
    unsigned char start[4] = {0};
    struct stat seen;
    FILE *file;
    size_t got = 0;
    int zip, ok = 0;
    if (stat(chosen->path, &seen) || (S_ISDIR(seen.st_mode) && (errno = EISDIR)) || !(file = fopen(chosen->path, "rb"))) {
        snprintf(why, why_size, Ui_Text("Could not read that file: %s"), strerror(errno));
        drop(chosen);
        return 0;
    }
    got = fread(start, 1, sizeof(start), file);
    fclose(file);
    zip = got == 4 && start[0] == 'P' && start[1] == 'K' && (start[2] == 3 || start[2] == 5);
    if (total) __atomic_store_n(total, (unsigned)seen.st_size, __ATOMIC_RELEASE);
    if (!seen.st_size)
        snprintf(why, why_size, "That file is empty.");
    else if (!zip && !place->most_other)
        snprintf(why, why_size, "That file is not a .zip.");
    else if ((unsigned long long)seen.st_size > (zip ? place->most : place->most_other))
        snprintf(why, why_size, "%s", place->too_big);
    else if (chosen->copy && !rename(chosen->path, place->path)) {
        if (done) __atomic_store_n(done, (unsigned)seen.st_size, __ATOMIC_RELEASE);
        ok = 1;
    } else
        ok = copy_file(chosen->path, place, (unsigned long long)seen.st_size, why, why_size, done, cancel);
    drop(chosen); /* moved already, or not wanted any more */
    if (ok)
        fprintf(stderr, "memories-pc: %s taken in as %s (%lld bytes)\n", place->what, place->path,
                (long long)seen.st_size);
    return ok;
}

/* --- the game's disc image, on a first run ------------------------------ */

/* The game's executable is in it, as game_files.c checks an image (SLUS_014.11 on a raw ISO 9660 image). */
static int is_the_disc(FILE *file)
{
    unsigned char sector[2048];
    unsigned lba, size;
    return GameFiles_FindFile(file, "SLUS_014.11", &lba, &size) && size > 2048 && size < (4u << 20) &&
           GameFiles_ReadSector(file, lba, sector) && !memcmp(sector, "PS-X EXE", 8);
}

/* The chosen image looked at and put in the game's folder as rpg-yfm.bin (`target`): 1; or 0, the reason shown. */
static int take_disc(const Chosen *chosen, char *target, size_t target_size, char *why, size_t why_size)
{
    char folder[1100], *slash;
    Place place = {target, folder, ~0ull, ~0ull, "", "the disc image", "the game's folder"};
    FILE *file = fopen(chosen->path, "rb");
    const char *title = "Unable to use this ROM";
    int fine = file && is_the_disc(file);
    if (!file) {
        snprintf(why, why_size, Ui_Text("Could not read that file: %s"), strerror(errno));
    } else if (!fine) {
        const char *region = GameFiles_OtherRegion(file);
        if (region)
            snprintf(why, why_size, Ui_Text("This is %s. The game needs the USA disc, SLUS-01411."), Ui_Text(region));
        else
            snprintf(why, why_size, "That file could not be read as a Forbidden Memories (USA, SLUS-01411) disc.\n\n"
                     "Choose the raw .bin file from your .bin/.cue pair, rather than the .cue file.");
    }
    if (file) fclose(file);
    if (fine) {
        Paths_WriteBegin();
        if (Paths_User(target, target_size, "game/rpg-yfm.bin")) {
            char reason[1300];
            snprintf(folder, sizeof(folder), "%s/game", Paths_UserDir());
            Paths_WriteError(reason, sizeof(reason), folder); /* mkdir's reason (Paths_MakeDirs) */
            snprintf(why, why_size, Ui_Text("The game could not use its storage folder, so the disc image cannot be copied.\n\n"
                     "Try again, or close the game and open it again.\n\n%s"), reason);
            title = TITLE;
        } else {
            snprintf(folder, sizeof(folder), "%s", target);
            if ((slash = strrchr(folder, '/')) != NULL) *slash = '\0';
            if (take_in(chosen, &place, why, why_size, NULL, NULL, NULL)) {
                IosUi_KeepOutOfBackups(target);
                return 1;
            }
        }
    }
    drop(chosen);
    Platform_ShowError(title, why);
    return 0;
}

/* The app's end, asked for while the picker is up. */
static int asked_to_quit(void)
{
    SDL_Event event;
    int quit = 0;
    while (SDL_PollEvent(&event))
        if (event.type == SDL_EVENT_QUIT) quit = 1;
    return quit;
}

/* First run (game_files.h): the welcome and the picker, again until an image is taken in (1), the player quits (0) or it
 * cannot go on (-1, why). */
int Platform_SelectDisc(char *path, size_t size, char *why, size_t why_size)
{
    int result = -2;
    Chosen chosen;
    if (!SDL_InitSubSystem(SDL_INIT_VIDEO)) {
        snprintf(why, why_size, Ui_Text("Could not open ROM setup: %s"), SDL_GetError());
        return -1;
    }
    while (result == -2) {
        const SDL_MessageBoxButtonData buttons[] = {
            {SDL_MESSAGEBOX_BUTTON_ESCAPEKEY_DEFAULT, 0, Ui_Text("Quit")},
            {SDL_MESSAGEBOX_BUTTON_RETURNKEY_DEFAULT, 1, Ui_Text("Choose disc image...")}
        };
        const SDL_MessageBoxData welcome = {
            SDL_MESSAGEBOX_INFORMATION, NULL, Ui_Text("Welcome to Forbidden Memories Recompiled"),
            Ui_Text("Choose your copy of Yu-Gi-Oh! Forbidden Memories to begin.\n\n"
                    "Select the .bin file of your USA disc (SLUS-01411), the .bin of a .bin/.cue pair.\n\n"
                    "The game copies it into its own folder (about 500 MB), so you can remove the file you chose "
                    "afterwards."),
            2, buttons, NULL
        };
        int button = 0, answer;
        if (!SDL_ShowMessageBox(&welcome, &button)) {
            snprintf(why, why_size, Ui_Text("Could not open ROM setup: %s"), SDL_GetError());
            result = -1;
        } else if (button != 1 || asked_to_quit()) {
            result = 0;
        } else if (!open_picker(ASKER_DISC, why, why_size)) {
            char reason[600];
            snprintf(reason, sizeof(reason), Ui_Text("Could not open the file picker: %s"), Ui_Text(why));
            snprintf(why, why_size, "%s", reason);
            result = -1;
        } else {
            while (!(answer = picked(ASKER_DISC, &chosen, why, why_size))) {
                if (asked_to_quit()) {
                    asker = ASKER_NONE; /* nobody waits for it now */
                    result = 0;
                    break;
                }
                SDL_Delay(10);
            }
            if (answer == -2) Platform_ShowError("Unable to use this ROM", why);
            else if (answer == 1 && take_disc(&chosen, path, size, why, why_size)) result = 1;
        }
    }
    SDL_QuitSubSystem(SDL_INIT_VIDEO);
    return result;
}

/* --- a mod's .zip (the Mods panel) --------------------------------------- */

static Chosen mod_chosen; /* the picker's answer, the import thread's from then on */
static int mod_named;     /* MEMORIES_IMPORT_ZIP's file is the answer to come */

int Platform_PickModZip(char *why, size_t why_size)
{
    const char *test = getenv("MEMORIES_IMPORT_ZIP");
    if (asker == ASKER_MOD || mod_named) return 0;
    if (test && *test) {
        memset(&mod_chosen, 0, sizeof(mod_chosen));
        snprintf(mod_chosen.path, sizeof(mod_chosen.path), "%s", test);
        mod_named = 1;
        return 0;
    }
    return open_picker(ASKER_MOD, why, why_size) ? 0 : -1;
}

int Platform_PickedModZip(char *why, size_t why_size)
{
    if (mod_named) {
        mod_named = 0;
        return 1;
    }
    return picked(ASKER_MOD, &mod_chosen, why, why_size);
}

/* On the import's thread (import_job.h), never the game's. */
int Platform_FetchModZip(char *path, size_t size, char *why, size_t why_size, unsigned *done, unsigned *total,
                         const int *cancel)
{
    char folder[1024], too_big[80];
    Place place = {path, folder, MODS_IMPORT_ZIP_BYTES, 0, too_big, "the .zip", "the mods folder"};
    if (Mods_InstallDirectory(folder, sizeof(folder)) ||
        snprintf(path, size, "%s/.incoming.zip", folder) >= (int)size) {
        snprintf(why, why_size, "Could not make the mods folder.");
        drop(&mod_chosen);
        return 0;
    }
    Mods_ImportCleanup(folder); /* what an import cut short left */
    snprintf(too_big, sizeof(too_big), Ui_Text("That file is too large for a mod (more than %lu MB)."),
             (unsigned long)(MODS_IMPORT_ZIP_BYTES >> 20) + 1);
    return take_in(&mod_chosen, &place, why, why_size, done, total, cancel);
}

/* Nothing opens the game with a file yet: its app says it takes none (package_ios.py). */
int Platform_OpenedModWaiting(void) { return 0; }

int Platform_TakeOpenedMod(char *why, size_t why_size)
{
    snprintf(why, why_size, "Could not find the file that was opened with the game.");
    return 0;
}

void Platform_DropOpenedMod(void) {}

/* --- a replay taken in (File > Play replay..., the Mods import) ----------- */

/* notes/replays.md, "Android": into replays/received/ (replay_list.h), then asked about as one chosen on the desktop is
 * (menu.c). A file is moved there at once, so no copy is ever under way (Platform_ReplayCopying). */
static struct {
    int answer; /* Platform_ChosenReplay's, 0 for none */
    char path[1100], why[400];
} replay;

static int receive_replay(const Chosen *chosen, char *why, size_t why_size)
{
    char folder[1100], partial[1100], too_big[96], *slash;
    Place place = {partial, folder, REPLAY_RECEIVED_BYTES, 0, too_big, "the replay", "the game's replays folder"};
    snprintf(too_big, sizeof(too_big), Ui_Text("That file is too large for a replay (more than %lu MB)."),
             (unsigned long)(REPLAY_RECEIVED_BYTES >> 20));
    if (ReplayList_ReceivedName(chosen->name, replay.path, sizeof(replay.path), partial, sizeof(partial))) {
        snprintf(why, why_size, "Could not make a name for the replay in the game's replays folder.");
        drop(chosen);
        return 0;
    }
    snprintf(folder, sizeof(folder), "%s", partial);
    if ((slash = strrchr(folder, '/')) != NULL) *slash = '\0';
    if (!take_in(chosen, &place, why, why_size, NULL, NULL, NULL)) return 0;
    if (rename(partial, replay.path)) {
        snprintf(why, why_size, Ui_Text("Could not put the replay in the game's replays folder: %s."), strerror(errno));
        remove(partial);
        return 0;
    }
    return 1;
}

void Platform_ChooseReplay(void)
{
    char reason[400];
    if (asker == ASKER_REPLAY || replay.answer) return;
    if (open_picker(ASKER_REPLAY, reason, sizeof(reason))) return;
    snprintf(replay.why, sizeof(replay.why), Ui_Text("Could not open the file picker: %s"), Ui_Text(reason));
    replay.answer = -2;
}

int Platform_ChosenReplay(char *path, size_t size, char *why, size_t why_size)
{
    int answer = replay.answer;
    if (!answer) {
        Chosen chosen;
        answer = picked(ASKER_REPLAY, &chosen, replay.why, sizeof(replay.why));
        if (answer == 1 && !receive_replay(&chosen, replay.why, sizeof(replay.why))) answer = -2;
    }
    replay.answer = 0;
    if (answer == -2) {
        fprintf(stderr, "memories-pc: replay: not taken in: %s\n", replay.why);
        snprintf(why, why_size, "%s", replay.why);
    } else if (answer == 1) {
        snprintf(path, size, "%s", replay.path);
    }
    return answer;
}

int Platform_ReplayPending(void) { return replay.answer || (asker == ASKER_REPLAY && IosUi_PickAnswered()); }

int Platform_ReplayCopying(unsigned *done, unsigned *total)
{
    *done = *total = 0;
    return 0;
}

void Platform_StopReplayCopy(void) {}

/* The Mods import's own copy (mods/.incoming.zip) turned out to be a replay: taken by the next Platform_ChosenReplay. */
int Platform_ReceiveReplayFile(const char *path, char *why, size_t why_size)
{
    Chosen chosen = {.copy = 1};
    snprintf(chosen.path, sizeof(chosen.path), "%s", path);
    if (replay.answer) {
        snprintf(why, why_size, "Another replay is being copied in: wait for it, or stop it.");
        return 0;
    }
    if (!receive_replay(&chosen, why, why_size)) return 0;
    replay.answer = 1;
    return 1;
}

int Platform_OpenedReplayWaiting(void) { return 0; }

int Platform_TakeOpenedReplay(char *why, size_t why_size)
{
    snprintf(why, why_size, "Could not find the file that was opened with the game.");
    return 0;
}

/* --- File > Import saves... (platform.h) ---------------------------------- */

static char saves_why[400]; /* why the picker did not open, for the next Platform_ChosenSavesImport */

void Platform_ChooseSavesImport(void)
{
    char reason[300];
    if (asker == ASKER_SAVES || open_picker(ASKER_SAVES, reason, sizeof(reason))) return;
    snprintf(saves_why, sizeof(saves_why), Ui_Text("Could not open the file picker: %s"), Ui_Text(reason));
}

int Platform_ChosenSavesImport(char *path, size_t size, char *why, size_t why_size)
{
    char folder[1024];
    Place place = {path, folder, SAVE_TRANSFER_BYTES, SAVE_SLOT_CARD_MAX, "That file is too large to be a saves file.",
                   "the saves file", "the imports folder"};
    Chosen chosen;
    int answer;
    if (saves_why[0]) {
        snprintf(why, why_size, "%s", saves_why);
        saves_why[0] = '\0';
        return -2;
    }
    if ((answer = picked(ASKER_SAVES, &chosen, why, why_size)) != 1) return answer;
    if (Paths_User(folder, sizeof(folder), "imports") || Paths_MakeDirs(folder) ||
        snprintf(path, size, "%s/incoming.yfmsaves", folder) >= (int)size) {
        snprintf(why, why_size, "Could not make the imports folder.");
        drop(&chosen);
        return -2;
    }
    return take_in(&chosen, &place, why, why_size, NULL, NULL, NULL) ? 1 : -2;
}

/* --- a file sent on (My replays, an export of the saves) ------------------- */

/* The share sheet has "Save to Files" itself. */
int Phone_DownloadsOffered(void) { return 0; }

int Phone_SaveToDownloads(const char *path, const char *mime, char *saved, size_t saved_size, char *why, size_t why_size)
{
    (void)path, (void)mime;
    if (saved_size) saved[0] = '\0';
    snprintf(why, why_size, "Use Share, and Save to Files there.");
    return 0;
}

/* `mime` is not asked for here: the file's name says its type. */
int Phone_ShareFile(const char *path, const char *mime, const char *subject, char *why, size_t why_size)
{
    const char *user = Paths_UserDir();
    size_t length = user ? strlen(user) : 0;
    char reason[300] = "";
    UiCall call = {UI_SHARE, 0, NULL, path, subject, reason, sizeof(reason)};
    (void)mime;
    if (!length || strncmp(path, user, length) ||
        (strncmp(path + length, "/replays/", 9) && strncmp(path + length, "/exports/", 9)) || strstr(path + length, "/../")) {
        snprintf(why, why_size, "Only the game's replays and saves can be shared from here.");
        return 0;
    }
    Memories_OnHostStack(ui_on_host, &call);
    if (!call.result) snprintf(why, why_size, "%s", Ui_Text(reason));
    else fprintf(stderr, "memories-pc: %s: to the share sheet\n", path);
    return call.result;
}

/* --- what the system cannot do ---------------------------------------------- */

int Platform_HasDesktopGL(void) { return 0; } /* OpenGL ES (sdl.c, es_wanted) */

const struct HdNet *Platform_HdNet(void) { return NULL; } /* the HD pack comes in as a mod's .zip */

int Platform_GuestMemoryHelp(char *why, size_t size)
{
    const char *failed = Memories_GuestMapError();
    snprintf(why, size, Ui_Text("The iPhone had no memory left for the game.\n\n"
             "Close the other apps, or turn the iPhone off and on, and open the game again.\n\n(%s)"), failed ? failed : "?");
    return 1;
}

static void say_open_again(void *unused)
{
    const SDL_MessageBoxButtonData close[] = {
        {SDL_MESSAGEBOX_BUTTON_RETURNKEY_DEFAULT | SDL_MESSAGEBOX_BUTTON_ESCAPEKEY_DEFAULT, 0, Ui_Text("Close the game")}};
    const SDL_MessageBoxData box = {
        SDL_MESSAGEBOX_INFORMATION, NULL, Ui_Text("Open the game again"),
        Ui_Text("The game has to start again for this, and an iPhone does not let it do that by itself.\n\n"
                "It closes now. Open it again and it goes on from here."),
        1, close, NULL
    };
    int button;
    (void)unused;
    if (Launch_Unattended()) return; /* a script's run: nobody to press it */
    if (!SDL_ShowMessageBox(&box, &button)) fprintf(stderr, "memories-pc: restart: no notice (%s)\n", SDL_GetError());
}

/* An app can neither start again nor start another: the player does it. What the game keeps is on disk already, as before
 * any restart. */
int Platform_RestartGame(void)
{
    Memories_OnHostStack(say_open_again, NULL); /* first: the words left for the next start are only good for a while */
    Recorder_BeforeRestart(); /* the recording's E line and its file */
    ModsWindow_StopJobs();
    Launch_BeforeRestart(); /* straight back to the game, past the launcher */
    fprintf(stderr, "memories-pc: restarting: the player opens the game again\n");
    Platform_RequestQuit();
    LibEtc_ExitIfQuit(); /* the way any quit goes */
    exit(0);
}

/* --- the start ------------------------------------------------------------------ */

/* Standard output and error into log.txt, the last start's beside it: a player can send them on from the Files app.
 * MEMORIES_NO_LOG_FILE=1 leaves them where they go (Xcode's console, simctl launch --console). */
static void log_to_file(const char *folder)
{
    const char *none = getenv("MEMORIES_NO_LOG_FILE");
    char path[1100], before[1100];
    int file;
    if ((none && *none && strcmp(none, "0")) || snprintf(path, sizeof(path), "%s/log.txt", folder) >= (int)sizeof(path) ||
        snprintf(before, sizeof(before), "%s/log-before.txt", folder) >= (int)sizeof(before))
        return;
    rename(path, before);
    if ((file = open(path, O_WRONLY | O_CREAT | O_TRUNC | O_APPEND, 0644)) < 0) return;
    fflush(NULL);
    dup2(file, STDOUT_FILENO);
    dup2(file, STDERR_FILENO);
    if (file > STDERR_FILENO) close(file);
    setvbuf(stdout, NULL, _IOLBF, 0);
    setvbuf(stderr, NULL, _IOLBF, 0);
}

/* An app gets no environment of its own: environment.txt in the player's folder, NAME=value per line, stands in for the
 * MEMORIES_* variables the desktop builds read, as on Android. For testing. */
static void read_environment(const char *folder)
{
    static char line[16384];
    char path[1100];
    FILE *file;
    if (snprintf(path, sizeof(path), "%s/environment.txt", folder) >= (int)sizeof(path) || !(file = fopen(path, "r"))) return;
    while (fgets(line, sizeof(line), file)) {
        char *equals = strchr(line, '=');
        line[strcspn(line, "\r\n")] = '\0';
        if (!equals || equals == line || line[0] == '#') continue;
        *equals = '\0';
        setenv(line, equals + 1, 1);
        fprintf(stderr, "memories-pc: environment.txt: %s=%s\n", line, equals + 1);
    }
    fclose(file);
}

/* The folder for the disc image there from the start, so that the player sees in the Files app where one goes; it and
 * what the game can make again stay out of the phone's backups, as does an image put in the folder itself. */
static void prepare_folders(const char *user)
{
    static const char *const kept_out[] = {"game", "cache"};
    char path[1300];
    struct dirent *entry;
    struct stat seen;
    DIR *folder;
    unsigned i;
    for (i = 0; i < sizeof(kept_out) / sizeof(kept_out[0]); i++) {
        snprintf(path, sizeof(path), "%s/%s", user, kept_out[i]);
        if (!Paths_MakeDirs(path)) IosUi_KeepOutOfBackups(path);
        else fprintf(stderr, "memories-pc: %s could not be made: %s\n", path, strerror(errno));
    }
    if (!(folder = opendir(user))) return;
    while ((entry = readdir(folder)) != NULL) {
        size_t length = strlen(entry->d_name);
        if (length <= 4 || strcasecmp(entry->d_name + length - 4, ".bin")) continue;
        if (snprintf(path, sizeof(path), "%s/%s", user, entry->d_name) < (int)sizeof(path) && !stat(path, &seen) &&
            S_ISREG(seen.st_mode))
            IosUi_KeepOutOfBackups(path);
    }
    closedir(folder);
}

/* SDL's main (ios_ui.m), once the app is up. */
int Memories_IosMain(int argc, char **argv)
{
    static char name[] = "memories-pc", documents[1024];
    char *args[] = {name, NULL};
    const char *user;
    (void)argc, (void)argv;
    if (IosUi_Documents(documents, sizeof(documents))) setenv("MEMORIES_USER_DIR", documents, 0);
    if ((user = getenv("MEMORIES_USER_DIR")) != NULL && *user) {
        log_to_file(user);
        read_environment(user);
        prepare_folders(user);
        fprintf(stderr, "memories-pc: iOS, user folder %s\n", user);
    } else {
        fprintf(stderr, "memories-pc: iOS gave the app no Documents folder\n");
    }
    IosUi_ClearPicked();
    /* The window is resizable, which SDL takes for "any orientation"; the game is a landscape picture. */
    SDL_SetHint(SDL_HINT_ORIENTATIONS, "LandscapeLeft LandscapeRight");
    /* The bar at the bottom of the screen dimmed, and a second swipe asked for: one while playing does not leave the game. */
    SDL_SetHint(SDL_HINT_IOS_HIDE_HOME_INDICATOR, "2");
    setenv("MEMORIES_FULLSCREEN", "1", 0);
    setenv("MEMORIES_NO_MONITOR", "1", 0); /* it starts a second process */
    setenv("MEMORIES_NO_UPDATE_CHECK", "1", 0);
    exit(Memories_Main(1, args)); /* SDL goes on running an app whose main returned */
}
#endif
