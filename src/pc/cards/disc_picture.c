/* Pictures for what a mod adds, made from the disc's own (disc_picture.h). */
#include "disc_picture.h"
#include "art.h"
#include "disc_art.h"
#include "disc_card.h"
#include "pc/mods/json.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define NAME_START "disc:"
/* WA_MRG sectors of the two banks of 48 x 48 portraits, a record of image
 * and palette each: the campaign scene's, by {fx}'s code from 0x41
 * (notes/dialog-portrait-bank.md), and Free Duel's, by duelist. */
#define DIALOG_SECTOR 0x1E6A
#define DIALOG_FIRST 0x41
#define DIALOG_COUNT 25
#define FREE_DUEL_SECTOR 0x1EAA
#define FREE_DUEL_COUNT 40
#define SECTOR 2048

void DiscPicture_ReadColors(const JsonValue *value, DiscColors *colors)
{
    colors->hue = (int)(Json_Number(Json_Member(value, "hue"), 0) % 360);
    colors->saturation = (int)Json_Number(Json_Member(value, "saturation"), 100);
    colors->light = (int)Json_Number(Json_Member(value, "light"), 100);
    if (colors->saturation < 0) colors->saturation = 0;
    if (colors->saturation > 400) colors->saturation = 400;
    if (colors->light < 0) colors->light = 0;
    if (colors->light > 400) colors->light = 400;
}

void DiscPicture_Name(char name[DISC_PICTURE_NAME], int card, const DiscColors *colors)
{
    snprintf(name, DISC_PICTURE_NAME, NAME_START "%d,%d,%d,%d", card, colors->hue, colors->saturation, colors->light);
}

int DiscPicture_IsName(const char *path) { return path && !strncmp(path, NAME_START, sizeof NAME_START - 1); }

/* --- the colors ------------------------------------------------------------ */

static double clamp(double value) { return value < 0 ? 0 : value > 1 ? 1 : value; }

/* The channel a hue has at `turn` sixths from red, between low and high. */
static double channel_at(double low, double high, double turn)
{
    while (turn < 0) turn += 6;
    while (turn >= 6) turn -= 6;
    if (turn < 1) return low + (high - low) * turn;
    if (turn < 3) return high;
    if (turn < 4) return low + (high - low) * (4 - turn);
    return low;
}

static int to_five(double value) { return (int)(clamp(value) * 31 + 0.5); }

static unsigned recolored(unsigned color, const DiscColors *colors)
{
    const double r = (color & 31) / 31.0, g = (color >> 5 & 31) / 31.0, b = (color >> 10 & 31) / 31.0;
    const double high = r > g ? (r > b ? r : b) : (g > b ? g : b), low = r < g ? (r < b ? r : b) : (g < b ? g : b);
    const double spread = high - low;
    double hue = 0, light = (high + low) / 2, saturation = 0, reach;
    if (spread > 0) {
        saturation = spread / (light > 0.5 ? 2 - high - low : high + low);
        hue = high == r ? (g - b) / spread : high == g ? 2 + (b - r) / spread : 4 + (r - g) / spread;
    }
    hue += colors->hue / 60.0;
    saturation = clamp(saturation * colors->saturation / 100);
    light = clamp(light * colors->light / 100);
    reach = light < 0.5 ? light * (1 + saturation) : light + saturation - light * saturation;
    return (color & 0x8000u) | (unsigned)to_five(channel_at(2 * light - reach, reach, hue + 2)) |
           (unsigned)to_five(channel_at(2 * light - reach, reach, hue)) << 5 |
           (unsigned)to_five(channel_at(2 * light - reach, reach, hue - 2)) << 10;
}

void DiscPicture_Recolor(unsigned char *clut, int count, const DiscColors *colors)
{
    int i;
    if (!colors->hue && colors->saturation == 100 && colors->light == 100) return;
    for (i = 0; i < count; i++) {
        unsigned color = clut[2 * i] | (unsigned)clut[2 * i + 1] << 8;
        if (!(color & 0x7FFF)) continue;   /* black, or the clear one */
        color = recolored(color, colors);
        /* None of them may become the clear one. */
        if (!color) color = 0x0421;
        clut[2 * i] = (unsigned char)color;
        clut[2 * i + 1] = (unsigned char)(color >> 8);
    }
}

/* --- the pictures ------------------------------------------------------------ */

int DiscPicture_Record(const char *name, unsigned char *record)
{
    DiscColors colors;
    int card;
    if (!DiscPicture_IsName(name) || sscanf(name + sizeof NAME_START - 1, "%d,%d,%d,%d", &card, &colors.hue,
                                            &colors.saturation, &colors.light) != 4 ||
        !DiscCard_Record(card, record))
        return 0;
    DiscPicture_Recolor(record + CARD_ART_CLUT, 256, &colors);
    DiscPicture_Recolor(record + CARD_THUMB_CLUT, 64, &colors);
    return 1;
}

static int bank_record(int sector, int index, unsigned char *record)
{
    static unsigned char sectors[3 * SECTOR];
    const int offset = index * PORTRAIT_RECORD;
    if (!DiscArt_Read(sector + offset / SECTOR, sectors, (int)sizeof sectors)) return 0;
    memcpy(record, sectors + offset % SECTOR, PORTRAIT_RECORD);
    return 1;
}

int DiscPicture_Face(const DiscFace *face, unsigned char *record)
{
    int ok = 0;
    if (face->from == DISC_FACE_DIALOG && face->number >= DIALOG_FIRST && face->number < DIALOG_FIRST + DIALOG_COUNT) {
        ok = bank_record(DIALOG_SECTOR, face->number - DIALOG_FIRST, record);
    } else if (face->from == DISC_FACE_DUELIST && face->number > 0 && face->number < FREE_DUEL_COUNT) {
        ok = bank_record(FREE_DUEL_SECTOR, face->number, record);
    } else if (face->from == DISC_FACE_CARD) {
        unsigned char *card = malloc(CARD_ART_RECORD);
        ok = card && DiscCard_Record(face->number, card) &&
             CardArt_PortraitFromRecord(card, face->x, face->y, face->side, record);
        free(card);
    }
    if (ok) DiscPicture_Recolor(record + PORTRAIT_PIXELS, 64, &face->colors);
    return ok;
}
