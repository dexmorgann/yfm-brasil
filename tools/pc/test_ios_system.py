#!/usr/bin/env python3
"""The iPhone's system part (src/pc/platform/ios.c) with a stand-in for its
screens (tests/pc/ios_test.c), built and run on this machine.

It needs SDL's headers, not its library: of any of the builds' dependencies
(tmp/pc), or --sdl-include.
"""
import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCES = ["tests/pc/ios_test.c", "src/pc/compat/fs.c", "src/pc/text/ui_text.c", "src/pc/text/ui_pt.c",
           *(f"src/pc/platform/{name}.c" for name in ("ios", "paths", "game_files"))]


def sdl_headers():
    found = [*sorted(ROOT.glob("tmp/pc/sdl-source/SDL3-*/include")), *sorted(ROOT.glob("tmp/pc/*-deps/**/include"))]
    return next((folder for folder in found if (folder / "SDL3/SDL.h").is_file()), None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdl-include", type=Path)
    parser.add_argument("--cc", default="cc")
    args = parser.parse_args()
    headers = args.sdl_include or sdl_headers()
    if not headers:
        print("no SDL3 headers under tmp/pc: build one of the games first, or give --sdl-include", file=sys.stderr)
        return 77   # CTest's word for a test left out
    out = ROOT / "tmp/pc/ios-system-test"
    out.mkdir(parents=True, exist_ok=True)
    program = out / "ios-test"
    # What ios_compat.h defines, without its Apple headers: this is the machine's own compiler.
    subprocess.run([args.cc, "-std=gnu11", "-g", "-O1", "-Wall", "-Wextra", "-Werror",
                    "-Wno-format-truncation", "-DMEMORIES_PC", "-DMEMORIES_IOS=1",
                    "-DMEMORIES_PHONE=1", "-Isrc", "-Itests/pc", "-isystem", str(headers), *SOURCES, "-lpthread",
                    "-o", str(program)], cwd=ROOT, check=True)
    subprocess.run([str(program)], cwd=out, check=True, timeout=60)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
