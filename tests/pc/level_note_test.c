/* The note a duel starts with (src/pc/cards/level_note.c): only in a duel, only at a level that has something to tell,
 * for its first seconds, and again in the next duel. The clock, the duel and the picture are stand-ins. */
#include <stdint.h>
static uint64_t now;
static uint64_t test_now(void) { return now; }
#define LEVEL_NOTE_NOW test_now
#include "../../src/pc/cards/level_note.c"
#include "pc/text/language.h"
#include <assert.h>
#include <stdlib.h>
#include <string.h>

unsigned char gMain_bActiveModeState, gMain_bModeRunnerStep;
u16 gDuel_wSceneStateFlags;
static int note = -1, note_step = -1;
static int view[4] = {100, 50, 640, 480};
static char drawn[160];
static int drawn_px;

int AiBrain_Note(int *step)
{
    *step = note_step;
    return note;
}
const char *AiLevels_Name(int level) { return level == 8 ? "Millennium Eye" : "?"; }
void FusionHelper_GetViewport(int *x, int *y, int *w, int *h)
{
    *x = view[0];
    *y = view[1];
    *w = view[2];
    *h = view[3];
}
int Menu_TextWidthScaled(const char *text, int scale) { return (int)strlen(text) * (scale & 0xffff) / 2; }
void Menu_DrawTextScaled(MenuCanvas *canvas, int x, int y, const char *text, uint32_t color, int scale)
{
    (void)color;
    assert(x > 0 && y > 0 && x < canvas->width && y < canvas->height);
    snprintf(drawn, sizeof(drawn), "%s", text);
    drawn_px = scale & 0xffff;
}

static MenuCanvas canvas;

/* Drawn (and signed) or not; the rectangle it says is the one it drew in. */
static int shows(void)
{
    int x, y, w, h, at, inside = 0, outside = 0;
    memset(canvas.pixels, 0, (size_t)canvas.width * (size_t)canvas.height * sizeof(*canvas.pixels));
    drawn[0] = 0;
    LevelNote_Draw(&canvas, &x, &y, &w, &h);
    for (at = 0; at < canvas.width * canvas.height; at++) {
        int px = at % canvas.width, py = at / canvas.width;
        if (!canvas.pixels[at]) continue;
        if (px >= x && px < x + w && py >= y && py < y + h) inside++;
        else outside++;
    }
    assert(!outside && inside == w * h && !!inside == !!drawn[0] && !!inside == !!LevelNote_Signature());
    if (inside) assert(x >= view[0] && y >= view[1] && x + w <= view[0] + view[2] && y + h <= view[1] + view[3] / 2);
    return inside > 0;
}

int main(void)
{
    unsigned first;
    canvas.width = canvas.stride = 900;
    canvas.height = 600;
    canvas.alpha = 1;
    canvas.pixels = calloc(900 * 600, sizeof(*canvas.pixels));
    assert(canvas.pixels);

    assert(!shows()); /* no duel, nothing to tell */
    note = 8;
    assert(!shows()); /* the title screen */
    gMain_bActiveModeState = 3;
    gMain_bModeRunnerStep = 0x81;
    gDuel_wSceneStateFlags = 1;
    assert(!shows()); /* the duel is still being set up */
    now = 100000;
    gDuel_wSceneStateFlags = 2 | 0x8000;
    assert(shows() && !strcmp(drawn, "Millennium Roulette: Millennium Eye") && drawn_px == 20);
    first = LevelNote_Signature();
    now += 5900;
    assert(shows() && LevelNote_Signature() == first);
    now += 200;
    assert(!shows()); /* six seconds later it is gone, for the rest of the duel */
    gDuel_wSceneStateFlags = 11;
    assert(!shows());
    gDuel_wSceneStateFlags = 13; /* the results... */
    assert(!shows());
    gDuel_wSceneStateFlags = 2; /* ...and the next duel, on the ladder */
    note = 10;
    note_step = 46;
    Ui_SetLanguage(LANGUAGE_PT);
    assert(shows() && !strcmp(drawn, "Escada do Faraó: degrau 46 de 100") && LevelNote_Signature() != first);
    first = LevelNote_Signature();
    view[0] = 0; /* the window changed */
    assert(LevelNote_Signature() != first);
    note = -1; /* a level with a name: nothing to tell */
    assert(!shows());

    /* A narrow picture: the letters shrink until the line fits. */
    note = 10;
    view[2] = 330;
    view[3] = 480;
    assert(shows() && drawn_px < 20);
    free(canvas.pixels);
    return 0;
}
