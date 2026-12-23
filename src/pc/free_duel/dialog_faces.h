#ifndef MEMORIES_PC_FREE_DUEL_DIALOG_FACES_H
#define MEMORIES_PC_FREE_DUEL_DIALOG_FACES_H
/* The small portraits beside the campaign's text box.
 *
 * The disc has 25 of them, {fx 41} to {fx 59}, which the campaign puts in
 * VRAM as it starts (notes/dialog-portrait-bank.md), and there is no room for
 * one more. A duelist a mod gives a portrait (Duelists_Portrait) is shown by
 * {fx 80 + its id} in the port's own texts, a tournament rival's (rivals.h)
 * and a scene's (story.h). Its picture goes over one of the disc's when a
 * text shows it, and the disc's goes back when a text shows that one: what a
 * scene leaves there is never seen in the next. */
#define DIALOG_FACE_OF(duelist) (0x80 | (duelist))

/* A text shows portrait `code` ({fx}'s number, from 0x41 up) where `shown`
 * was: its picture is put in VRAM if it may not be there. The code of its
 * place there, 0x41 to 0x59, or 0 for a duelist with no portrait. */
int DialogFaces_Show(int code, int shown);

#endif
