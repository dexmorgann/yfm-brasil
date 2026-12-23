#ifndef MEMORIES_PC_CARDS_DISC_PICTURE_H
#define MEMORIES_PC_CARDS_DISC_PICTURE_H
/* Pictures for what a mod adds, made from the player's own disc.
 *
 * A mod ships none of the game's pictures. A card or a duelist it adds may
 * instead name one of the disc's, which is read when it is first shown and,
 * if asked, turned to other colors, so that a new card is told from the one
 * whose picture it borrows:
 *
 *   a card's      "picture": {"card": 628, "hue": 40, "saturation": 120, "light": 90}
 *   a duelist's   "face": {"dialog": "0x4B"}          a small portrait of the dialogues
 *                 "face": {"duelist": "Simon Muran"}  a Free Duel one
 *                 "face": {"card": 628, "crop": [20, 8, 64]}   part of a card's picture
 *
 * "hue" turns the colors round, in degrees; "saturation" and "light" are
 * percentages of what they were (100 each when left out); a face takes the
 * three as well. "crop" is a square of the card's 102 by 96 picture, its left,
 * top and side; the middle without it. */
#include <stddef.h>

struct JsonValue;

typedef struct {
    int hue, saturation, light;
} DiscColors;

enum { DISC_FACE_NONE, DISC_FACE_DIALOG, DISC_FACE_DUELIST, DISC_FACE_CARD };
typedef struct {
    int from, number;                  /* what it is of, and which one */
    int x, y, side;                    /* of a card's picture */
    DiscColors colors;
} DiscFace;

/* The three of a "picture" or a "face", what is left out as it was. */
void DiscPicture_ReadColors(const struct JsonValue *value, DiscColors *colors);

/* What the card pictures' cache names such a picture by where a PNG has its
 * path; never a path, which it does not look for on the disk. */
#define DISC_PICTURE_NAME 64
void DiscPicture_Name(char name[DISC_PICTURE_NAME], int card, const DiscColors *colors);
int DiscPicture_IsName(const char *path);
/* A card's record (art.h, CARD_ART_RECORD bytes) by that name: its picture
 * and its thumbnail in the colors asked. 0 when the disc cannot be read. */
int DiscPicture_Record(const char *name, unsigned char *record);

/* A Free Duel portrait (PORTRAIT_RECORD bytes); 0 when it cannot be read. */
int DiscPicture_Face(const DiscFace *face, unsigned char *record);

/* The colors of `count` palette entries, BGR555 as the disc keeps them:
 * black, and the bit over the color, stay. */
void DiscPicture_Recolor(unsigned char *clut, int count, const DiscColors *colors);

#endif
