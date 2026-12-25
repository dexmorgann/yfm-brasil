#ifndef MEMORIES_PC_LAUNCH_H
#define MEMORIES_PC_LAUNCH_H
/* How a start goes before there is a game: whether somebody is at it, which
 * language a first one speaks, and whether the launcher (launcher_window.h)
 * comes up before the game does. No window and no SDL here
 * (tests/pc/launch_test.c). Main thread only. */

/* Nonzero when this run is a script's, a test's, a tool's or a replay's:
 * nobody is there to press Play, and it must do what it did the day before,
 * so it gets no launcher and, but for the player's own replays, no language of
 * its own choosing. */
int Launch_Unattended(void);
/* A replay of the player's own is played (0) or recorded (1) from this start's
 * first frame (Recorder_Prepare, which reads the request a restart left):
 * unattended too. Said before the replay sets anything of its own. */
void Launch_ForReplay(int recorded);

/* Before anything is loaded, at the very start: the language of the port's own
 * words (ui_text.h) for what may stop a start or ask for the disc image, from
 * the settings file as it is on the disk. Platform_Open's settings follow. */
void Launch_FirstWords(void);

/* After Settings_Load: where neither the player's settings.txt nor the
 * environment says a language, this start speaks Portuguese, when its text is
 * there (language.h). The settings' own default stays the console's English,
 * which is what a replay or a test without the key means. A replay that says
 * its language is played in it, and the choice is what the menus go back to at
 * its end; a recording from the first frame is made in the player's. */
void Launch_ChooseLanguage(void);

/* Whether the launcher comes up now, before the game: once a start, with
 * somebody at it, unless the player turned it off (SET_LAUNCHER, "Show this
 * when the game opens") or the game restarted itself after they had pressed
 * Play. MEMORIES_LAUNCHER=1 or 0 says it either way. */
int Launch_ShowsLauncher(void);
/* The player pressed Play: from here on a restart the game makes by itself
 * (a language, mods, saves brought in) goes straight back to the game. */
void Launch_Played(void);
/* The game is about to restart itself (Platform_RestartGame): leaves word of
 * it for the next start, a small file in the player's folder, since on
 * Windows the new process does not get this one's environment. */
void Launch_BeforeRestart(void);
/* The restart did not happen after all. */
void Launch_RestartFailed(void);
#endif
