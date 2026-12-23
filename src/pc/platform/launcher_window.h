#ifndef MEMORIES_PC_LAUNCHER_WINDOW_H
#define MEMORIES_PC_LAUNCHER_WINDOW_H
/* The launcher: what a player settles before a game, on one screen. How hard
 * it is (ai_levels.h), the cards a win gives, the speed, the language, and
 * the ways into the Mods and Controls windows. It comes up before the game
 * (launch.h, Platform_RunLauncher) and again from Game > Launcher...
 *
 * A panel (panel.h) on every platform, drawn by code: no pictures to ship.
 * Every part of it answers a finger, a mouse, the keyboard and a controller.
 * A choice is saved as it is made, through the settings the menus have; the
 * launcher keeps nothing of its own. Display-free (tests/pc/launcher_test.c;
 * tools/pc/test_launcher.py has the game's own); main thread only. */
#include "menu.h"

/* What the player left it for (LauncherWindow_TakeAction). */
typedef enum { LAUNCHER_NOTHING, LAUNCHER_PLAY, LAUNCHER_MODS, LAUNCHER_CONTROLS, LAUNCHER_QUIT } LauncherAction;

/* 1: there is no game yet, so its button is Play, Escape asks to quit and a
 * language is taken up at once. 0, as at first: it is over a game. */
void LauncherWindow_SetBeforeGame(int before);
void LauncherWindow_Init(void);
void LauncherWindow_Resize(int width, int height);
/* The scene behind it over the whole window, a phone's cutouts included, then
 * the launcher in its part of it. */
void LauncherWindow_DrawScene(MenuCanvas *window);
void LauncherWindow_Draw(MenuCanvas *canvas);
/* Returns 1 to close the panel: TakeAction says why. */
int LauncherWindow_Event(const MenuEvent *event);
/* A controller's newly pressed buttons (PS1 bits), the same way: the D-pad
 * moves, Cross chooses, Circle goes back, Start plays. */
int LauncherWindow_Pad(uint16_t pressed);
/* Whether the last event or drag changed what is shown. */
int LauncherWindow_Redraws(void);
/* A finger that went down at x, y moved dy pixels. */
void LauncherWindow_Drag(int x, int y, int dy);
/* The window's close button: always 1. */
int LauncherWindow_RequestClose(void);
/* Why it closed, once; LAUNCHER_NOTHING when it only stepped aside. */
LauncherAction LauncherWindow_TakeAction(void);

/* Where a part of it is now, in the canvas's pixels, for tests and scripted
 * taps: 0 when it is not on screen. A list's entries are LAUNCHER_UI_ENTRY
 * on, by their place in it. */
enum {
    LAUNCHER_UI_PLAY, LAUNCHER_UI_LEVEL, LAUNCHER_UI_LEVEL_PREVIOUS, LAUNCHER_UI_LEVEL_NEXT,
    LAUNCHER_UI_DROPS,                       /* 1, 3 and 5 cards */
    LAUNCHER_UI_SPEED = LAUNCHER_UI_DROPS + 3, /* 50% to 400%, then uncapped */
    LAUNCHER_UI_LANGUAGE = LAUNCHER_UI_SPEED + 7,
    LAUNCHER_UI_SHOW, LAUNCHER_UI_INTRO, LAUNCHER_UI_FUSION,
    LAUNCHER_UI_MODS, LAUNCHER_UI_CONTROLS, LAUNCHER_UI_QUIT, LAUNCHER_UI_LIST_CLOSE,
    LAUNCHER_UI_ENTRY = 100
};
int LauncherWindow_Locate(int id, int *x, int *y);
#endif
