/* <SDL3/SDL_opengl.h> on iOS, found before SDL's own (this folder comes
 * first: tools/pc/guest_build.py). SDL's is empty there ("No OpenGL on iOS"),
 * but the port's renderers are written against its types, tokens and
 * prototypes on every system, Android's OpenGL ES included, where SDL's is
 * whole. So SDL's is read here as another system's. The calls themselves are
 * OpenGL ES 3's, from OpenGLES.framework; the few of desktop OpenGL's old
 * fixed function are answered by render/gl_desktop_none.c, as on Android. */
#ifndef MEMORIES_PC_COMPAT_IOS_SDL_OPENGL_H
#define MEMORIES_PC_COMPAT_IOS_SDL_OPENGL_H
#include <SDL3/SDL_platform.h>
#pragma push_macro("SDL_PLATFORM_IOS")
#undef SDL_PLATFORM_IOS
#include_next <SDL3/SDL_opengl.h>
#pragma pop_macro("SDL_PLATFORM_IOS")
#endif
