#ifndef MEMORIES_PC_UPDATE_CHECK_H
#define MEMORIES_PC_UPDATE_CHECK_H
/* Help > updates (notes/updates.md). At start, and from Help > Check for
 * updates now, a thread of its own asks GitHub for the releases of the
 * repository this build was made in (Memories_Repository; without one there
 * is no check, and Help has no rows for it);
 * a newer one is announced in a notice over the picture (Menu_ShowNotice)
 * with Release page, Skip this version and Later. The game only tells: it
 * never downloads or installs a release, the player does that. Nothing here
 * blocks the game: the network is the thread's, and the main thread only
 * looks at its answer once a frame.
 *
 * The check at start is on by default (check_for_updates). It is
 * skipped when this build has no release version (a development build) or
 * no repository,
 * headless or with scripted input (MEMORIES_HEADLESS, MEMORIES_INPUT,
 * MEMORIES_SDL_SCRIPT), and whenever MEMORIES_NO_UPDATE_CHECK is set to
 * anything but 0. For tests, MEMORIES_UPDATE_URL names another release list
 * (which also lets scripted runs check) and MEMORIES_UPDATE_CURRENT another
 * running version. */

/* Once, after Platform_Open: starts the check if it is wanted. */
void Update_Start(void);
/* Main thread, once a frame: shows what the thread found. */
void Update_Frame(void);
/* Help > Check for updates now: always answers, "up to date" included. */
void Update_CheckNow(void);
/* Whether there are releases to look at: a repository's, or a test's list. */
int Update_HasReleases(void);
/* Help > Releases page. */
void Update_OpenReleases(void);
/* Help > Original project's page: the port this edition is built on. */
void Update_OpenOriginal(void);
/* "Version v0.1.0", or "Development build", in the menus' language: the Help menu's last row. The same buffer every time,
 * so asking again after a change of language puts the row right too. */
const char *Update_VersionLabel(void);

#endif
