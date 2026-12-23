/* The card tests have no disc to borrow a picture from (disc_picture.c has a
 * test of its own, disc_picture_test.c): a card's "picture" is read, and none
 * is ever made. */
#include "pc/cards/disc_picture.h"
#include <stdio.h>
#include <string.h>

void DiscPicture_ReadColors(const struct JsonValue *value, DiscColors *colors)
{
    (void)value;
    colors->hue = 0;
    colors->saturation = colors->light = 100;
}
void DiscPicture_Name(char name[DISC_PICTURE_NAME], int card, const DiscColors *colors)
{
    (void)colors;
    snprintf(name, DISC_PICTURE_NAME, "disc:%d,0,100,100", card);
}
int DiscPicture_IsName(const char *path) { return !strncmp(path, "disc:", 5); }
int DiscPicture_Record(const char *name, unsigned char *record)
{
    (void)name;
    (void)record;
    return 0;
}
