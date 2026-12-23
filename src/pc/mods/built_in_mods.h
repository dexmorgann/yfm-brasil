#ifndef MEMORIES_PC_MODS_BUILT_IN_MODS_H
#define MEMORIES_PC_MODS_BUILT_IN_MODS_H
/* The code mods that are part of the game's own executable, for a system that
 * runs no code but what came signed with the app: the iPhone. The table is
 * written by tools/pc/build_ios_mods.py from the mods in mods/ that have code,
 * and ObjectLoader_LoadPath (object_loader.c) answers from it where the Mac's
 * game loads a library. Everything else about such a mod is as it always is:
 * its folder, with its mod.json and its files, comes beside the executable,
 * and it is turned on and off in Game > Mods. */
#include <stdint.h>

typedef struct {
    const char *path;     /* below the program's folder: "mods/<folder>/<library>.dylib", as the Mac's file is named */
    uint32_t hash;        /* of its code, as LoadedObject's is */
    void *entry;          /* its MemoriesModInit */
    void (*add)(void);    /* gives its globals to the translated runtime */
    void (*remove)(void); /* takes them back */
} BuiltInMod;

extern const BuiltInMod Memories_BuiltInMods[];
extern const unsigned Memories_BuiltInModCount;
#endif
