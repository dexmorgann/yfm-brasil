/* What a duel's opponent plays at, as the duel starts (level_note.h). Drawn by the host as View > Duel rank is, so it
 * reaches neither VRAM nor a recording. */
#define _POSIX_C_SOURCE 200809L /* clock_gettime, under -std=c11 on glibc (log.c does the same) */
#define D_8009B360_AS_SIDE_ARRAY
#include "level_note.h"
#include "ai_brain.h"
#include "ai_levels.h"
#include "fusion_helper.h"
#include "pc/text/ui_text.h"
#include "game/duel_scene.h"
#include <stdint.h>
#include <stdio.h>
#include <time.h>

extern unsigned char gMain_bActiveModeState, gMain_bModeRunnerStep;

/* Scene phases, as rank_meter.c has them: from the first draw to the turn switch. */
enum { PHASE_FIRST_DRAW = 2, PHASE_LAST_PLAY = 11 };
/* Real time, not the game's: read at any game speed. */
enum { SHOWN_MS = 6000 };

#ifndef LEVEL_NOTE_NOW
static uint64_t now_ms(void)
{
    struct timespec now;
    clock_gettime(CLOCK_MONOTONIC, &now);
    return (uint64_t)now.tv_sec * 1000 + (uint64_t)now.tv_nsec / 1000000;
}
#define LEVEL_NOTE_NOW now_ms
#endif

/* The level to tell, or -1. */
static int told(int *step)
{
    static uint64_t since;
    static int counting;
    int phase = gDuel_wSceneStateFlags & DUEL_SCENE_PHASE_MASK, level = AiBrain_Note(step);
    if (level < 0 || (gMain_bActiveModeState & 31) != 3 || gMain_bModeRunnerStep != 0x81 || phase < PHASE_FIRST_DRAW ||
        phase > PHASE_LAST_PLAY) {
        counting = 0; /* the next duel's is from its start */
        return -1;
    }
    if (!counting) {
        counting = 1;
        since = LEVEL_NOTE_NOW();
    }
    return LEVEL_NOTE_NOW() - since < SHOWN_MS ? level : -1;
}

unsigned LevelNote_Signature(void)
{
    int x, y, w, h, step, level = told(&step);
    if (level < 0) return 0;
    FusionHelper_GetViewport(&x, &y, &w, &h);
    return ((((unsigned)level * 131u + (unsigned)step + 2u) * 4099u + (unsigned)x) * 4099u + (unsigned)y) * 31u +
           (unsigned)w * 7u + (unsigned)h + 1u;
}

static void band(MenuCanvas *canvas, int x, int y, int w, int h)
{
    for (int row = y; row < y + h; row++) {
        for (int column = x; column < x + w; column++) {
            if (row < 0 || column < 0 || row >= canvas->height || column >= canvas->width) continue;
            uint32_t *at = canvas->pixels + (size_t)row * (size_t)canvas->stride + (size_t)column;
            int edge = row == y || row == y + h - 1 || column == x || column == x + w - 1;
            if (!canvas->alpha) *at = edge ? 0xffe8b84bu : 0xff14142cu;
            else *at = edge ? 0xffe8b84bu : 0xe014142cu;
        }
    }
}

/* One line in a band across the middle, above the cards. */
void LevelNote_Draw(MenuCanvas *canvas, int *x, int *y, int *w, int *h)
{
    int left, top, width, height, step, px, level = told(&step);
    char text[160];
    *x = *y = *w = *h = 0;
    if (level < 0) return;
    FusionHelper_GetViewport(&left, &top, &width, &height);
    if (width <= 0 || height <= 0) return;
    if (step >= 0) snprintf(text, sizeof(text), Ui_Text("Pharaoh's Ladder: step %d of 100"), step);
    else snprintf(text, sizeof(text), Ui_Text("Millennium Roulette: %s"), Ui_Text(AiLevels_Name(level)));
    px = height / 24 < 13 ? 13 : height / 24;
    while (px > 13 && Menu_TextWidthScaled(text, MENU_TEXT_PX(px)) + 2 * px > width) px--;
    *w = Menu_TextWidthScaled(text, MENU_TEXT_PX(px)) + 2 * px;
    *h = px * 2;
    *x = left + (width - *w) / 2;
    *y = top + height / 5 - *h / 2;
    band(canvas, *x, *y, *w, *h);
    Menu_DrawTextScaled(canvas, *x + px, *y + *h / 2, text, 0xffffe08au, MENU_TEXT_PX(px));
}
