#ifndef MEMORIES_PC_LEVEL_NOTE_H
#define MEMORIES_PC_LEVEL_NOTE_H
#include "pc/platform/menu.h"
/* The first seconds of a duel at a level that is not the same in every one
 * (Game > Difficulty; ai_levels.h): which level the roulette drew, or the
 * ladder's step, over the picture. Nothing at the other levels. */
unsigned LevelNote_Signature(void);
void LevelNote_Draw(MenuCanvas *, int *x, int *y, int *w, int *h);
#endif
