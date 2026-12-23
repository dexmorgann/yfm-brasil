/* The launcher for tests that link panel.c without the game's settings and tables: it shows nothing. */
#include "pc/platform/launcher_window.h"

void LauncherWindow_SetBeforeGame(int before) { (void)before; }
void LauncherWindow_Init(void) {}
void LauncherWindow_Resize(int width, int height) { (void)width, (void)height; }
void LauncherWindow_DrawScene(MenuCanvas *window) { (void)window; }
void LauncherWindow_Draw(MenuCanvas *canvas) { (void)canvas; }
int LauncherWindow_Event(const MenuEvent *event) { return (void)event, 0; }
int LauncherWindow_Pad(uint16_t pressed) { return (void)pressed, 0; }
int LauncherWindow_Redraws(void) { return 0; }
void LauncherWindow_Drag(int x, int y, int dy) { (void)x, (void)y, (void)dy; }
int LauncherWindow_RequestClose(void) { return 1; }
LauncherAction LauncherWindow_TakeAction(void) { return LAUNCHER_NOTHING; }
int LauncherWindow_Locate(int id, int *x, int *y) { return (void)id, (void)x, (void)y, 0; }
