/* The portraits beside the campaign's text (src/pc/free_duel/dialog_faces.h):
 * VRAM is a grid of names here, and after whatever a text shows, the place it
 * is told to look at must hold that picture, image and palette. */
#ifdef NDEBUG
#undef NDEBUG
#endif
#include "pc/free_duel/dialog_faces.h"
#include "pc/free_duel/duelists.h"
#include "pc/cards/art.h"
#include "pc/cards/disc_picture.h"
#include "types.h"
#include "psyq/libgte.h"
#include "psyq/libgpu.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

#define FIRST 0x41
#define COUNT 25

/* A picture's bytes are all its name: the disc's {fx} code, or a duelist's id
 * and 0x80; and its palette's the same, turned over. */
static void draw(unsigned char *record, int name)
{
    memset(record, name, PORTRAIT_PIXELS);
    memset(record + PORTRAIT_PIXELS, name ^ 0xFF, PORTRAIT_RECORD - PORTRAIT_PIXELS);
}

static unsigned char own[128][PORTRAIT_RECORD];
const unsigned char *Duelists_Portrait(int duelist)
{
    assert(duelist > 0 && duelist < 128);
    return duelist == 77 ? NULL : own[duelist];
}

static int disc_ok = 1, disc_reads;
int DiscPicture_Face(const DiscFace *face, unsigned char *record)
{
    assert(face->from == DISC_FACE_DIALOG && face->number >= FIRST && face->number < FIRST + COUNT);
    assert(!face->colors.hue && face->colors.saturation == 100 && face->colors.light == 100);
    disc_reads++;
    if (disc_ok) draw(record, face->number);
    return disc_ok;
}

/* The bank as Campaign_LoadScenePackage lays it out, and nothing else of VRAM. */
static int images[COUNT], palettes[COUNT];
int LoadImage(RECT *rect, u32 *pixels)
{
    const unsigned char *bytes = (const unsigned char *)pixels;
    int i;
    for (i = 0; i < COUNT; i++) {
        if (rect->w == 24 && rect->h == 48 && rect->x == 0x380 + i % 5 * 24 && rect->y == i / 5 * 48) {
            assert(bytes[0] == bytes[24 * 48 * 2 - 1]);
            images[i] = bytes[0];
            return 0;
        }
        if (rect->w == 64 && rect->h == 1 && rect->x == (i < 16 ? 0x380 : 0x3C0) && rect->y == 0xF0 + i % 16) {
            assert(bytes[0] == bytes[127]);
            palettes[i] = bytes[0] ^ 0xFF;
            return 0;
        }
    }
    assert(!"outside the bank");
    return 0;
}

static void campaign_starts(void)
{
    int i;
    for (i = 0; i < COUNT; i++) images[i] = palettes[i] = FIRST + i;
}

/* The text shows `code`; the place it then stands in, checked. */
static int show(int code, int shown)
{
    const int place = DialogFaces_Show(code, shown);
    assert(place >= FIRST && place < FIRST + COUNT);
    assert(images[place - FIRST] == code && palettes[place - FIRST] == code);
    return place;
}

int main(void)
{
    int i, j, shown;
    for (i = 1; i < 128; i++) draw(own[i], DIALOG_FACE_OF(i));
    /* The disc's own, with nothing else shown: each where it was. */
    campaign_starts();
    for (i = FIRST; i < FIRST + COUNT; i++) assert(show(i, -1) == i);
    /* Any after any other, a mod's or the disc's, and always the right one; a
     * mod's never goes under the one that is still on the screen. */
    for (i = FIRST; i < 0x100; i++) {
        if (i >= FIRST + COUNT && i <= 0x80) continue;
        for (j = FIRST; j < 0x100; j++) {
            int place;
            if ((j >= FIRST + COUNT && j <= 0x80) || i == DIALOG_FACE_OF(77) || j == DIALOG_FACE_OF(77)) continue;
            campaign_starts();
            shown = show(i, -1);
            place = show(j, shown);
            assert(j < 0x80 ? place == j : place != shown);
        }
    }
    /* Many of a mod's in turn, and the campaign's palace guard and mages after them. */
    campaign_starts();
    for (i = 1, shown = -1; i < 60; i++) shown = show(DIALOG_FACE_OF(i), shown);
    for (i = FIRST; i < FIRST + COUNT; i++) assert(show(i, shown) == i);
    /* A duelist with no portrait (a state from before its mod changed) shows nobody. */
    assert(!DialogFaces_Show(DIALOG_FACE_OF(77), -1));
    /* The disc is read for the two that may have been covered alone; one that
     * cannot be read leaves what is there. */
    campaign_starts();
    disc_reads = 0;
    for (i = FIRST; i < FIRST + COUNT; i++) show(i, -1);
    assert(disc_reads == 2);
    disc_ok = 0;
    for (i = FIRST; i < FIRST + COUNT; i++) assert(show(i, -1) == i);
    puts("dialog faces: ok");
    return 0;
}
