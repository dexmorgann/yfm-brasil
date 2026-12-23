#ifndef MEMORIES_PC_IOS_UI_H
#define MEMORIES_PC_IOS_UI_H
/* What ios.c asks of the iPhone's own screens (ios_ui.m, Objective-C): the
 * file picker, the share sheet, the app's folders. ios.c decides what to do
 * with the answers, in plain C (tests/pc/ios_test.c answers for these).
 *
 * On the main thread only, which on an iPhone is the game's too, and never on
 * the game's own stack (Memories_OnHostStack, state.h). */
#include <stddef.h>

/* The app's Documents folder, which the Files app shows as the game's own
 * under "On My iPhone": 1, or 0 when the system gives none. */
int IosUi_Documents(char *path, size_t size);
/* `path` (a file or a folder with all it holds) is left out of the phone's
 * backups: 1 when it is there and was marked. */
int IosUi_KeepOutOfBackups(const char *path);

/* The system's file picker, for one file of any kind, over the game or, before
 * it has a window, over a black one: 1 once it is up, 0 with why. */
int IosUi_PickFile(char *why, size_t why_size);
/* Whether the picker opened last is answered. */
int IosUi_PickAnswered(void);
/* Its answer, given once. IOS_PICK_CHOSEN: `path` is a copy of the chosen
 * file that the system made for the app, which has to move it or remove it,
 * and `name` the file's own name; IOS_PICK_FAILED: why. */
enum { IOS_PICK_OPEN, IOS_PICK_CHOSEN, IOS_PICK_NONE, IOS_PICK_FAILED };
int IosUi_PickedFile(char *path, size_t size, char *name, size_t name_size, char *why, size_t why_size);
/* Copies of chosen files that an earlier start did not get to move, removed. */
void IosUi_ClearPicked(void);

/* The system's share sheet with the file in it: 1 once it is up, 0 with why. */
int IosUi_ShareFile(const char *path, const char *subject, char *why, size_t why_size);
#endif
