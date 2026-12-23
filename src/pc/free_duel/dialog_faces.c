/* dialog_faces.h. */
#include "dialog_faces.h"
#include "duelists.h"
#include "pc/cards/art.h"
#include "pc/cards/disc_picture.h"
#include "types.h"
#include "psyq/libgte.h"
#include "psyq/libgpu.h"

#define FIRST 0x41
/* The two places a duelist's own takes, those of the palace's guard and of
 * one of its mages. Two, so that a picture never changes under the portrait
 * on the screen, which the frame being drawn still has. */
#define PLACE 0x53
#define OTHER_PLACE 0x52

/* As Campaign_LoadScenePackage puts the disc's: five a row of 24 words by 48,
 * and the palettes from y 0xF0 down, 16 a column. */
static void put(int place, const u32 *record)
{
    const int index = place - FIRST;
    RECT rect;
    rect.x = (short)(0x380 + index % 5 * 24);
    rect.y = (short)(index / 5 * 48);
    rect.w = 24;
    rect.h = 48;
    LoadImage(&rect, (u32 *)record);
    rect.x = (short)(0x380 + index / 16 * 64);
    rect.y = (short)(0xF0 + index % 16);
    rect.w = 64;
    rect.h = 1;
    LoadImage(&rect, (u32 *)record + PORTRAIT_PIXELS / 4);
}

int DialogFaces_Show(int code, int shown)
{
    static u32 record[PORTRAIT_RECORD / 4];
    if (code > 0x80) {
        const int place = shown == PLACE ? OTHER_PLACE : PLACE;
        const unsigned char *own = Duelists_Portrait(code & 0x7F);
        if (!own) return 0;
        put(place, (const u32 *)(const void *)own);
        return place;
    }
    if (code == PLACE || code == OTHER_PLACE) {
        const DiscFace disc = {.from = DISC_FACE_DIALOG, .number = code, .colors = {0, 100, 100}};
        if (DiscPicture_Face(&disc, (unsigned char *)record)) put(code, record);
    }
    return code;
}
