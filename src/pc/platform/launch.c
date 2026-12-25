/* A start before there is a game (launch.h). */
#define _POSIX_C_SOURCE 200809L
#include "pc/compat/fs.h"
#include "launch.h"
#include "paths.h"
#include "settings.h"
#include "pc/text/language.h"
#include "pc/text/ui_text.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* What a restart leaves in the player's folder: the time, in seconds. As the
 * replays' own requests (replay_file.c), an old one is not honoured: the
 * restart it was for never came up. */
#define RESTARTED "restarted.txt"
#ifdef MEMORIES_IOS
#define FRESH_SECONDS 600 /* the player opens the game again (ios.c) */
#else
#define FRESH_SECONDS 120
#endif
#define SKEW_SECONDS 10

static int for_replay, for_recording, by_script, played, left_word;

static int is_set(const char *name)
{
    const char *value = getenv(name);
    return value && *value;
}

static int driven(void)
{
    /* Every knob that drives the game, or looks at what it does, by itself.
     * The ones that only say where things are (MEMORIES_DISC, _USER_DIR, _MODS_DIR, a setting's own) are not:
     * a player's shortcut may have them. */
    static const char *const knobs[] = {
        "MEMORIES_HEADLESS", "MEMORIES_INPUT", "MEMORIES_INPUT2", "MEMORIES_SDL_SCRIPT", "MEMORIES_CONTROL",
        "MEMORIES_PLAY", "MEMORIES_RECORD", "MEMORIES_LOAD_STATE", "MEMORIES_SAVE_STATE", "MEMORIES_TITLE_AT",
        "MEMORIES_MODE_AT", "MEMORIES_DECKS_AT", "MEMORIES_SCALE_AT", "MEMORIES_DETERMINISTIC", "MEMORIES_DUMP_FRAME",
        "MEMORIES_DUMP_FRAMES", "MEMORIES_DUMP_PICTURE", "MEMORIES_DUMP_VRAM", "MEMORIES_DUMP_AUDIO",
        "MEMORIES_FRAME_HASHES", "MEMORIES_WINDOW_SHOT", "MEMORIES_CRASH_TEST", "MEMORIES_HANG_TEST",
        "MEMORIES_CREDITS", "MEMORIES_DUEL_EFFECTS", "MEMORIES_DEBUG_DECK",
    };
    unsigned i;
    for (i = 0; i < sizeof(knobs) / sizeof(knobs[0]); i++)
        if (is_set(knobs[i])) return 1;
    return 0;
}

int Launch_Unattended(void) { return for_replay || driven(); }

void Launch_ForReplay(int recorded)
{
    by_script = driven(); /* before the replay's own start state is a variable as a script's is (recorder.c) */
    for_replay = 1;
    for_recording = recorded;
}

void Launch_FirstWords(void)
{
    int language;
    if (Launch_Unattended()) return;
    Ui_SetLanguage(Settings_Peek(SET_LANGUAGE, &language) ? language : LANGUAGE_PT);
}

void Launch_ChooseLanguage(void)
{
    if (Settings_InFile(SET_LANGUAGE) || is_set("MEMORIES_LANGUAGE") || (for_replay ? by_script : driven()) ||
        !Language_Available(LANGUAGE_PT))
        return;
    /* A replay plays in the language it says, and this one waits under it, for the menus to go back to at its end. */
    if (for_replay && !for_recording && !Settings_Overridden(SET_LANGUAGE)) return;
    Settings_Set(SET_LANGUAGE, LANGUAGE_PT);
}

static int marker_path(char *path, size_t size)
{
    int length = snprintf(path, size, "%s/" RESTARTED, Paths_UserDir());
    return length > 0 && (size_t)length < size;
}

/* 1 when the last process restarted the game on purpose, just now. The word
 * is taken whatever it says, so it is good for one start. */
static int take_word(void)
{
    char path[1100], line[40] = "";
    long long made, now = (long long)time(NULL);
    char *end;
    FILE *file;
    if (!marker_path(path, sizeof(path)) || !(file = fopen(path, "r"))) return 0;
    if (!fgets(line, (int)sizeof(line), file)) line[0] = '\0';
    fclose(file);
    if (remove(path)) {
        fprintf(stderr, "memories-pc: launcher: %s cannot be removed, so it is not honoured\n", path);
        return 0;
    }
    made = strtoll(line, &end, 10);
    return end != line && made - now <= SKEW_SECONDS && now - made <= FRESH_SECONDS;
}

int Launch_ShowsLauncher(void)
{
    static int asked;
    const char *wanted = getenv("MEMORIES_LAUNCHER");
    int restarted;
    if (asked) return 0;
    asked = 1;
    restarted = take_word();
    if (restarted) played = 1; /* and so is the next restart's */
    if (wanted && *wanted) return strcmp(wanted, "0") != 0;
    if (Launch_Unattended() || restarted || !Settings_Get(SET_LAUNCHER)) {
        played = 1;
        return 0;
    }
    return 1;
}

void Launch_Played(void) { played = 1; }

void Launch_BeforeRestart(void)
{
    char path[1100];
    FILE *file;
    if (!played || !marker_path(path, sizeof(path)) || !(file = fopen(path, "w"))) return;
    fprintf(file, "%lld\n", (long long)time(NULL));
    fclose(file);
    left_word = 1;
}

void Launch_RestartFailed(void)
{
    char path[1100];
    if (left_word && marker_path(path, sizeof(path))) remove(path);
    left_word = 0;
}
