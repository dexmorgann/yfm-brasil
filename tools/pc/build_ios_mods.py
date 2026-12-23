"""The code mods that come with the game, linked into the iPhone's.

iOS runs no code but what is signed with the app, so the mods the Mac's
package carries as libraries (package_macos.py) are objects of the game's own
executable here. Each goes through the same guest pass, with its names kept
apart from the game's and the other mods' (build_mod_arm64.compile_units,
`own`), and into a table (src/pc/mods/built_in_mods.h) that the game's loader
answers from in the place of the system's. A mod someone else wrote code for
cannot run there at all; the Mods window says so. One without code is only
files, and works as it does everywhere.
"""

import concurrent.futures
import hashlib
import json
import re
import subprocess
from pathlib import Path

from build_config import ROOT
from build_mod_arm64 import (
    SYSTEM_MATH_IMPORTS,
    SYSTEM_RUNTIME_IMPORTS,
    compile_units,
    mod_aliases,
    mod_flags,
    mod_pins,
)
from guest_build import compat_flags, darwin_flags, maps


def code_mods():
    """(folder, library) of each mod of the repository that has code, the
    library under the name src/pc/mods/mods.c gives the Mac's."""
    tracked = subprocess.check_output(
        ["git", "ls-files", "-z", "mods/*/mod.json"], cwd=ROOT, text=True
    ).split("\0")
    found = []
    for name in sorted(filter(None, tracked)):
        library = json.loads((ROOT / name).read_text(encoding="utf-8-sig")).get("library")
        if library:
            stem = library[:-2] if library.endswith(".o") else library
            found.append((Path(name).parent, stem if "." in stem else stem + ".dylib"))
    return found


def own_prefix(folder):
    """What goes before a mod's names: its folder's, as an identifier."""
    return "Mod_" + re.sub(r"[^A-Za-z0-9]", "_", folder.name) + "__"


def symbols(nm, objects):
    """(defined, undefined): the C names of the objects' external symbols."""
    defined, undefined = set(), set()
    for line in subprocess.check_output([nm, "-g", *objects], text=True).splitlines():
        words = line.split()
        if len(words) < 2 or words[-1].endswith(":"):
            continue
        # Mach-O puts one underscore before a C name.
        (undefined if words[-2] in ("U", "w") else defined).add(words[-1].removeprefix("_"))
    return defined, undefined - defined


def table(mods):
    """The C of the table, and of what it calls."""
    lines = [
        "/* The code mods linked into this game: tools/pc/build_ios_mods.py. */",
        '#include "pc/mods/built_in_mods.h"',
    ]
    for mod in mods:
        own, routines = mod["own"], mod["routines"]
        lines += [f"extern void {own}MemoriesModInit(void);"]
        lines += [f"extern void {name}(void); extern void {name}_Unregister(void);" for name in routines]
        lines += [f"static void {own}Add(void) {{ {' '.join(name + '();' for name in routines)} }}"]
        lines += [
            f"static void {own}Remove(void) {{ {' '.join(name + '_Unregister();' for name in reversed(routines))} }}"
        ]
    lines += ["const BuiltInMod Memories_BuiltInMods[] = {"]
    lines += [
        f'    {{"{mod["path"]}", 0x{mod["hash"]:08x}u, (void *){mod["own"]}MemoriesModInit, '
        f'{mod["own"]}Add, {mod["own"]}Remove}},'
        for mod in mods
    ]
    lines += ["};", f"const unsigned Memories_BuiltInModCount = {len(mods)};", ""]
    return "\n".join(lines)


def build(game, compiler, sdk, nm, jobs=8):
    """The objects to link: every mod's, and the table's. `game` is the build
    folder, once its exports are known (build_arm64.generate_mod_exports)."""
    summary = json.loads((game / "summary.json").read_text())
    signatures = json.loads((game / "mod_signatures.json").read_text())
    provided = set((game / "exports.txt").read_text().split()) | SYSTEM_MATH_IMPORTS | SYSTEM_RUNTIME_IMPORTS
    aliases, pins = mod_aliases(summary), mod_pins(summary, maps().values())
    output = game / "mods"

    def one(job):
        folder, library = job
        directory, own = ROOT / folder, own_prefix(folder)
        work = output / folder.name
        work.mkdir(parents=True, exist_ok=True)
        objects, routines = compile_units(
            sorted(directory.glob("*.c")), work, compiler, sdk, mod_flags(sdk, directory), aliases, signatures, pins, own
        )
        missing = sorted(symbols(nm, objects)[1] - provided)
        if missing:
            raise SystemExit(f"{folder}: the game does not provide: {', '.join(missing)}")
        code = hashlib.sha256()
        for index in range(len(objects)):
            code.update((work / f"{index}.ll").read_bytes())
        return {
            "path": f"{folder.as_posix()}/{library}",
            "hash": int(code.hexdigest()[:8], 16),
            "own": own,
            "routines": routines,
            "objects": objects,
        }

    with concurrent.futures.ThreadPoolExecutor(jobs) as pool:
        mods = list(pool.map(one, code_mods()))
    source, obj = output / "built_in_mods.c", output / "built_in_mods.o"
    source.write_text(table(mods))
    subprocess.run(
        [compiler, *darwin_flags(sdk), *compat_flags(sdk), "-std=gnu11", "-O2", "-I" + str(ROOT / "src"),
         "-c", str(source), "-o", str(obj)],
        check=True,
    )
    print(f"Linked in {len(mods)} code mods: " + ", ".join(Path(mod["path"]).parent.name for mod in mods), flush=True)
    return [path for mod in mods for path in mod["objects"]] + [str(obj)]
