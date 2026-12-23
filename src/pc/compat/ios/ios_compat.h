/* Included first in every unit of the iPhone's game (tools/pc/guest_build.py),
 * the assembly's too, as android_compat.h is in the Android builds. Apple's
 * compilers define __APPLE__ for both of its systems, so the port's
 * `#ifdef __APPLE__` is macOS and iOS alike (the C library, Mach-O, CoreText,
 * the translated backend); what only one of them has asks for one of these:
 *
 *   MEMORIES_IOS    the iPhone's game, on a device or in the simulator;
 *   MEMORIES_PHONE  a game that is a phone's app: this one and Android's. The
 *                   whole screen, no window of its own to resize, no folder
 *                   dialog, a share sheet, OpenGL ES, one process.
 *
 * Nothing else is here: the units choose their feature macros before their
 * first system header. */
#ifndef MEMORIES_PC_COMPAT_IOS_H
#define MEMORIES_PC_COMPAT_IOS_H
#define MEMORIES_IOS 1
#define MEMORIES_PHONE 1
#endif
