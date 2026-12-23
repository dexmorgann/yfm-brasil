/* A start before there is a game (src/pc/platform/launch.h): who gets the launcher, which language a first start
 * speaks, and the word a restart leaves for the next one. Each case is a start of its own, so each runs in a process
 * of its own: the program calls itself with the case's name. */
#define _POSIX_C_SOURCE 200809L
#include "pc/platform/launch.h"
#include "pc/platform/settings.h"
#include "pc/text/language.h"
#include "pc/text/ui_text.h"
#include "scratch.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

/* The packs beside the game, as Language_Available finds them. */
int Language_Available(int language)
{
    return language == LANGUAGE_US || (language == LANGUAGE_PT && !getenv("TEST_NO_PACK"));
}

static const char *user(void) { return getenv("MEMORIES_USER_DIR"); }

static void write_file(const char *name, const char *text)
{
    char path[1200];
    FILE *file;
    snprintf(path, sizeof(path), "%s/%s", user(), name);
    file = fopen(path, "wb");
    assert(file);
    fputs(text, file);
    assert(!fclose(file));
}

static int there(const char *name)
{
    char path[1200];
    FILE *file;
    snprintf(path, sizeof(path), "%s/%s", user(), name);
    file = fopen(path, "rb");
    if (file) fclose(file);
    return file != NULL;
}

static void word_of(long long seconds_ago)
{
    char text[64];
    snprintf(text, sizeof(text), "%lld\n", (long long)time(NULL) - seconds_ago);
    write_file("restarted.txt", text);
}

static int portuguese(void) { return strcmp(Ui_Text("Play"), "Play") != 0; }

/* A first start, with nothing of the player's: Portuguese, in the port's words from the first line and in the game's
 * once the settings are read, and the launcher, once. */
static void first(void)
{
    Launch_FirstWords();
    assert(portuguese());
    Settings_Load();
    assert(Settings_Get(SET_LANGUAGE) == LANGUAGE_US);
    Launch_ChooseLanguage();
    assert(Settings_Get(SET_LANGUAGE) == LANGUAGE_PT);
    assert(Launch_ShowsLauncher() && !Launch_ShowsLauncher());
    /* Closed before Play: a restart from here brings the launcher up again. */
    Launch_BeforeRestart();
    assert(!there("restarted.txt"));
    Launch_Played();
    Launch_BeforeRestart();
    assert(there("restarted.txt"));
    Launch_RestartFailed();
    assert(!there("restarted.txt"));
}

/* Without the pack the game stays in English: a language it could not show is not chosen. */
static void nopack(void)
{
    Settings_Load();
    Launch_ChooseLanguage();
    assert(Settings_Get(SET_LANGUAGE) == LANGUAGE_US);
}

/* What the player chose stays: English said in the file is English, not "no language yet". */
static void english(void)
{
    write_file("settings.txt", "language=0\n");
    Launch_FirstWords();
    assert(!portuguese());
    Settings_Load();
    Launch_ChooseLanguage();
    assert(Settings_Get(SET_LANGUAGE) == LANGUAGE_US && Launch_ShowsLauncher());
}

static void variable(void)
{
    assert(!setenv("MEMORIES_LANGUAGE", "2", 1));
    Launch_FirstWords();
    assert(!portuguese());
    Settings_Load();
    Launch_ChooseLanguage();
    assert(Settings_Get(SET_LANGUAGE) == 2);
}

/* "Show this when the game opens", unticked: straight to the game, and a restart too. */
static void off(void)
{
    write_file("settings.txt", "launcher=0\n");
    Settings_Load();
    assert(!Launch_ShowsLauncher());
    Launch_BeforeRestart();
    assert(there("restarted.txt"));
}

/* The game restarted itself after Play: no launcher, the word is taken, and the next restart leaves one as well. */
static void restarted(void)
{
    word_of(3);
    Settings_Load();
    assert(!Launch_ShowsLauncher() && !there("restarted.txt"));
    Launch_BeforeRestart();
    assert(there("restarted.txt"));
}

/* An old word (the restart it was for never came up), one from the future and one that says nothing are taken away, and
 * the launcher comes up. */
static void stale(void)
{
    word_of(500);
    Settings_Load();
    assert(Launch_ShowsLauncher() && !there("restarted.txt"));
}

static void future(void)
{
    word_of(-500);
    Settings_Load();
    assert(Launch_ShowsLauncher() && !there("restarted.txt"));
}

static void nonsense(void)
{
    write_file("restarted.txt", "soon\n");
    Settings_Load();
    assert(Launch_ShowsLauncher() && !there("restarted.txt"));
}

/* A script's, a test's or a tool's start: as it was before there was a launcher, in the console's English. */
static void scripted(void)
{
    assert(!setenv("MEMORIES_INPUT", "10:START", 1));
    Launch_FirstWords();
    assert(Launch_Unattended() && !portuguese());
    Settings_Load();
    Launch_ChooseLanguage();
    assert(Settings_Get(SET_LANGUAGE) == LANGUAGE_US && !Launch_ShowsLauncher());
}

static void replay(void)
{
    assert(!Launch_Unattended());
    Launch_ForReplay();
    assert(Launch_Unattended());
    Settings_Load();
    Launch_ChooseLanguage();
    assert(Settings_Get(SET_LANGUAGE) == LANGUAGE_US && !Launch_ShowsLauncher());
}

/* MEMORIES_LAUNCHER says it either way: 1 for a picture of it in a scripted run, 0 for a shortcut to the game. */
static void forced(void)
{
    assert(!setenv("MEMORIES_INPUT", "10:START", 1) && !setenv("MEMORIES_LAUNCHER", "1", 1));
    Settings_Load();
    assert(Launch_ShowsLauncher());
}

static void refused(void)
{
    assert(!setenv("MEMORIES_LAUNCHER", "0", 1));
    Settings_Load();
    assert(!Launch_ShowsLauncher());
}

static const struct { const char *name; void (*run)(void); } cases[] = {
    {"first", first}, {"nopack", nopack}, {"english", english}, {"variable", variable}, {"off", off},
    {"restarted", restarted}, {"stale", stale}, {"future", future}, {"nonsense", nonsense}, {"scripted", scripted},
    {"replay", replay}, {"forced", forced}, {"refused", refused},
};

int main(int argc, char **argv)
{
    char directory[SCRATCH_MAX], path[SCRATCH_MAX + 32], command[SCRATCH_MAX + 1200];
    unsigned i;
    if (argc > 1) {
        for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
            if (strcmp(cases[i].name, argv[1])) continue;
            if (!strcmp(argv[1], "nopack")) assert(!setenv("TEST_NO_PACK", "1", 1));
            cases[i].run();
            return 0;
        }
        fprintf(stderr, "launch_test: no case called %s\n", argv[1]);
        return 2;
    }
    assert(scratch_dir(directory, sizeof(directory), "memories-launch"));
    for (i = 0; i < sizeof(cases) / sizeof(cases[0]); i++) {
        snprintf(path, sizeof(path), "%s/user", directory);
        assert(!mkdir(path, 0777));
        assert(!setenv("MEMORIES_USER_DIR", path, 1));
        snprintf(path, sizeof(path), "%s/user/settings.txt", directory);
        assert(!setenv("MEMORIES_SETTINGS", path, 1));
#ifdef _WIN32
        snprintf(command, sizeof(command), "\"\"%s\" %s\"", argv[0], cases[i].name);
#else
        snprintf(command, sizeof(command), "'%s' %s", argv[0], cases[i].name);
#endif
        if (system(command)) {
            fprintf(stderr, "launch_test: the case \"%s\" failed\n", cases[i].name);
            return 1;
        }
        remove(path);
        snprintf(path, sizeof(path), "%s/user/restarted.txt", directory);
        remove(path);
        snprintf(path, sizeof(path), "%s/user", directory);
        assert(!rmdir(path));
    }
    printf("%u starts\n", i);
    return 0;
}
