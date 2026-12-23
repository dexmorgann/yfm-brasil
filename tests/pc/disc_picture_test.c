/* Pictures borrowed from the disc (src/pc/cards/disc_picture.c): how one is
 * named, the colors it is turned to, and which record each kind of face is
 * read from. The disc is a fixture whose bytes say where they are from. */
#ifdef NDEBUG
#undef NDEBUG
#endif
#include "pc/cards/art.h"
#include "pc/cards/disc_art.h"
#include "pc/cards/disc_card.h"
#include "pc/cards/disc_picture.h"
#include "pc/mods/json.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

static int disc_ok = 1, card_read, cut_x, cut_y, cut_side;

int DiscCard_Record(int id, unsigned char *record)
{
    if (!disc_ok || id < 1 || id > 722) return 0;
    card_read = id;
    memset(record, 0, CARD_ART_RECORD);
    record[CARD_ART_CLUT + 2] = 0x1F;            /* entry 1: red */
    record[CARD_THUMB_CLUT + 2] = 0xE0;          /* entry 1: green */
    record[CARD_THUMB_CLUT + 3] = 0x03;
    return 1;
}
/* A bank's record starts with its sector's low byte and its own number. */
static int read_sector, read_offset;
int DiscArt_Read(int sector, void *out, int bytes)
{
    int i;
    if (!disc_ok) return 0;
    read_sector = sector;
    assert(bytes == 3 * 2048);
    for (i = 0; i < bytes; i++) ((unsigned char *)out)[i] = (unsigned char)((sector * 2048 + i) / PORTRAIT_RECORD);
    read_offset = sector * 2048;
    return 1;
}
int CardArt_PortraitFromRecord(const unsigned char *card, int x, int y, int side, unsigned char *record)
{
    assert(card[CARD_ART_CLUT + 2] == 0x1F);
    cut_x = x;
    cut_y = y;
    cut_side = side;
    memset(record, 0, PORTRAIT_RECORD);
    record[PORTRAIT_PIXELS + 2] = 0x1F;
    return 1;
}

static unsigned entry(const unsigned char *clut, int i) { return clut[2 * i] | (unsigned)clut[2 * i + 1] << 8; }

static void colors(void)
{
    /* clear, red, green, blue, white, a red with the bit over it, gray */
    static const unsigned short from[] = {0, 0x001F, 0x03E0, 0x7C00, 0x7FFF, 0x801F, 0x4210};
    unsigned char clut[14];
    DiscColors change = {120, 100, 100};
    int i;
    for (i = 0; i < 7; i++) {
        clut[2 * i] = (unsigned char)from[i];
        clut[2 * i + 1] = (unsigned char)(from[i] >> 8);
    }
    DiscPicture_Recolor(clut, 7, &change);   /* red to green, green to blue, blue to red; grays stay */
    assert(entry(clut, 0) == 0 && entry(clut, 1) == 0x03E0 && entry(clut, 2) == 0x7C00 && entry(clut, 3) == 0x001F);
    assert(entry(clut, 4) == 0x7FFF && entry(clut, 5) == 0x83E0 && entry(clut, 6) == 0x4210);
    change.hue = -120;                       /* and back */
    DiscPicture_Recolor(clut, 7, &change);
    for (i = 0; i < 7; i++) assert(entry(clut, i) == from[i]);
    change.hue = 0;
    change.saturation = 0;                   /* gray, as light as it was */
    DiscPicture_Recolor(clut, 7, &change);
    assert(entry(clut, 1) == entry(clut, 2) && entry(clut, 2) == entry(clut, 3) && (entry(clut, 1) & 31) == 16);
    change.light = 0;                        /* black, and never the clear entry */
    DiscPicture_Recolor(clut, 7, &change);
    assert(entry(clut, 0) == 0 && entry(clut, 1) == 0x0421 && entry(clut, 4) == 0x0421);
}

static void names(void)
{
    static unsigned char record[CARD_ART_RECORD];
    char name[DISC_PICTURE_NAME], error[100];
    JsonDocument *value = Json_Parse("{\"hue\": 480, \"light\": 9000}", error, sizeof error);
    DiscColors change;
    DiscPicture_ReadColors(Json_Root(value), &change);
    assert(change.hue == 120 && change.saturation == 100 && change.light == 400);
    DiscPicture_ReadColors(NULL, &change);
    assert(change.hue == 0 && change.saturation == 100 && change.light == 100);
    Json_Free(value);
    change.hue = 120;
    DiscPicture_Name(name, 628, &change);
    assert(DiscPicture_IsName(name) && !DiscPicture_IsName("art/628.png") && !DiscPicture_IsName(NULL));
    assert(DiscPicture_Record(name, record) && card_read == 628);
    assert(entry(record + CARD_ART_CLUT, 1) == 0x03E0 && entry(record + CARD_THUMB_CLUT, 1) == 0x7C00);
    DiscPicture_Name(name, 723, &change);
    assert(!DiscPicture_Record(name, record) && !DiscPicture_Record("disc:", record));
    disc_ok = 0;
    DiscPicture_Name(name, 1, &change);
    assert(!DiscPicture_Record(name, record));
    disc_ok = 1;
}

static void faces(void)
{
    static unsigned char record[PORTRAIT_RECORD];
    DiscFace face = {DISC_FACE_DIALOG, 0x4B, 0, 0, 0, {0, 100, 100}};
    /* The eleventh of the dialogues' bank, whole. */
    assert(DiscPicture_Face(&face, record));
    assert(read_sector == 0x1E6A + 10 * PORTRAIT_RECORD / 2048);
    face.from = DISC_FACE_DUELIST;
    face.number = 1;
    assert(DiscPicture_Face(&face, record) && read_sector == 0x1EAA + 1);
    face.number = 39;
    assert(DiscPicture_Face(&face, record) && read_sector == 0x1EAA + 39 * PORTRAIT_RECORD / 2048);
    face.number = 40;
    assert(!DiscPicture_Face(&face, record));
    face.number = 0;
    assert(!DiscPicture_Face(&face, record));
    face.from = DISC_FACE_DIALOG;
    face.number = 0x40;
    assert(!DiscPicture_Face(&face, record));
    face.number = 0x5A;
    assert(!DiscPicture_Face(&face, record));
    /* Part of a card's picture, in other colors. */
    face.from = DISC_FACE_CARD;
    face.number = 35;
    face.x = 20;
    face.y = 8;
    face.side = 64;
    face.colors.hue = 240;
    assert(DiscPicture_Face(&face, record) && card_read == 35 && cut_x == 20 && cut_y == 8 && cut_side == 64);
    assert(entry(record + PORTRAIT_PIXELS, 1) == 0x7C00);
    face.from = DISC_FACE_NONE;
    assert(!DiscPicture_Face(&face, record));
}

int main(void)
{
    colors();
    names();
    faces();
    puts("disc picture: ok");
    return 0;
}
