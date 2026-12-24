#!/usr/bin/env python3
"""The launcher and the game's menus in the built game, without a disc.

The program takes a PS-X EXE's path as its first argument. This gives it one with nothing in it, which is enough for all
that comes before the game's first instruction: the launcher and, with MEMORIES_TEST_MENUS=1, the game's window over an
empty picture. On a screen of its own (Xvfb, software OpenGL) it checks that

- the launcher comes up, and what the keyboard chooses in it is in settings.txt: difficulty, cards, speed, language;
- the same by finger, on a phone's screen, where the taps go by the places the launcher itself reports;
- the game's own Game menu sets the cards of a win.

The windows are saved as pictures, to look at. Everything stays in tmp/pc/launcher-test (or --out).

    python3 tools/pc/test_launcher.py [--executable PATH] [--out DIR]
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tmp/pc/launcher-test"
EXECUTABLE = ROOT / "tmp/pc/game32/memories-pc"
SYSROOT = ROOT / "tmp/pc/linux-sysroot"
PHONE = "2400x1080@2.75"
LOAD, SIZE = 0x80010000, 0x1D0000
# The C library's own files: the program keeps the system's.
C_LIBRARY = re.compile(r"(ld-|lib(BrokenLocale|SegFault|anl|c|crypt|dl|m|memusage|nsl|nss_\w+|pcprofile|pthread|resolv|rt|"
                       r"thread_db|util)[-.])")


def empty_exe(path):
    """A PS-X EXE of zeros, at the game's address and of about its size."""
    header = bytearray(0x800)
    header[:8] = b"PS-X EXE"
    struct.pack_into("<4I", header, 0x10, LOAD, 0, LOAD, SIZE)
    path.write_bytes(bytes(header) + bytes(SIZE))


def graphics(out):
    """The 32-bit OpenGL this machine has, or the build's Linux sysroot's where it has none."""
    drivers = "usr/lib/i386-linux-gnu/dri"
    if (Path("/") / drivers).is_dir() or not (SYSROOT / drivers).is_dir():
        return {}
    folder = out / "lib"
    folder.mkdir(exist_ok=True)
    for at in ("lib/i386-linux-gnu", "usr/lib/i386-linux-gnu"):
        for library in (SYSROOT / at).glob("*.so*"):
            link = folder / library.name
            if not C_LIBRARY.match(library.name) and not link.is_symlink():
                link.symlink_to(library.resolve())
    return {"LD_LIBRARY_PATH": str(folder), "LIBGL_DRIVERS_PATH": str(SYSROOT / drivers)}


class Screen:
    """A display of our own, on a number Xvfb finds free."""

    def __enter__(self):
        read, write = os.pipe()
        self.server = subprocess.Popen(["Xvfb", "-displayfd", str(write), "-screen", "0", "2600x1500x24", "+extension", "GLX"],
                                       pass_fds=[write], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        os.close(write)
        with os.fdopen(read) as said:
            self.name = ":" + said.readline().strip()
        assert self.name != ":", "Xvfb did not start"
        return self

    def __exit__(self, *_):
        self.server.terminate()
        self.server.wait()


class Program:
    def __init__(self, executable, out, screen):
        self.executable, self.out, self.screen = executable, out, screen
        self.more = graphics(out)
        self.exe = out / "empty.exe"
        empty_exe(self.exe)

    def run(self, label, script, **variables):
        """One run from a new player's folder: its settings, its log, and the picture of its last "shot"."""
        folder = self.out / label
        shutil.rmtree(folder, ignore_errors=True)
        (folder / "user").mkdir(parents=True)
        env = {name: value for name, value in os.environ.items() if not name.startswith("MEMORIES_")}
        env.update(self.more, DISPLAY=self.screen.name, SDL_AUDIODRIVER="dummy", LIBGL_ALWAYS_SOFTWARE="1", LP_NUM_THREADS="1",
                   MEMORIES_USER_DIR=str(folder / "user"), MEMORIES_SCREENSHOT_DIR=str(folder), MEMORIES_LAUNCHER="1",
                   MEMORIES_PANELS="overlay", MEMORIES_SDL_SCRIPT=",".join(script), **variables)
        with open(folder / "run.log", "w") as log:
            code = subprocess.run([self.executable, self.exe], env=env, cwd=folder, stdout=log, stderr=log, timeout=20).returncode
        text = (folder / "run.log").read_text(errors="replace")
        assert code == 0, f"{label}: the program ended with {code}: {folder / 'run.log'}"
        pictures = sorted(folder.glob("*.bmp"))
        for picture in pictures:
            pixels = picture.read_bytes()[54:]
            assert len(set(pixels[i:i + 4] for i in range(0, len(pixels) - 4, 4004))) > 8, f"{label}: an empty picture"
        file = folder / "user" / "settings.txt"
        lines = file.read_text().splitlines() if file.exists() else []
        return dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#")), text, pictures


def check(label, settings, wanted):
    wrong = {name: (settings.get(name), value) for name, value in wanted.items() if settings.get(name) != value}
    assert not wrong, f"{label}: settings.txt has (found, wanted) {wrong}"


SECOND = "13"   # the difficulty listed after the first (src/pc/cards/ai_levels.c's listed[]): My Difficulty


def keyboard(program):
    keys = ["down", "down", "right",             # the first shows the focus, on Play; Difficulty: the next level
            "down", "right", "right",            # Cards per win: 3, 5
            "down", "right", "right",            # Game speed: 150%, 200%
            "down", "return", "up", "return"]    # Language: the last of its list
    script = ["+900:key:" + keys[0]] + ["+60:key:" + key for key in keys[1:]] + ["+300:shot", "+200:key:escape", "+100:key:escape"]
    settings, log, pictures = program.run("keyboard", script)
    check("keyboard", settings, {"difficulty": SECOND, "card_drops": "5", "speed": "200", "language": "6"})
    assert "launcher: shown before the game" in log and "launcher: quit" in log and len(pictures) == 1


def finger(program):
    _, log, _ = program.run("phone-places", ["+900:quit"], MEMORIES_TEST_WINDOW=PHONE, MEMORIES_TRACE="window")
    said = re.findall(r"panel widgets:(.*)", log)
    assert said, "the launcher did not say where its parts are"
    at = {name: place.replace(",", ":") for name, place in (part.split("=") for part in said[-1].split())}
    names = ("level-next", "drops-3", "speed-200", "show", "quit")
    assert all(name in at for name in names), f"a part of the launcher is out of sight on {PHONE}: {sorted(at)}"
    settings, log, pictures = program.run("phone", [f"+900:touch:{at['level-next']}", f"+150:touch:{at['drops-3']}",
                                                    f"+150:touch:{at['speed-200']}", f"+150:touch:{at['show']}", "+300:shot",
                                                    f"+300:touch:{at['quit']}"], MEMORIES_TEST_WINDOW=PHONE, MEMORIES_LANGUAGE="6")
    check("phone", settings, {"difficulty": SECOND, "card_drops": "3", "speed": "200", "launcher": "0"})
    assert "launcher: quit" in log and len(pictures) == 1


def menus(program):
    """Game is the fourth from the bar's end; Cards per win its third row, and 5 the submenu's."""
    script = ["+900:key:f10"] + ["+80:key:left"] * 4 + ["+80:key:down"] * 2 + ["+80:key:right", "+80:key:down", "+80:key:down",
                                                                             "+300:shot", "+200:key:return", "+300:quit"]
    settings, _, pictures = program.run("menus", script, MEMORIES_TEST_MENUS="1")
    check("menus", settings, {"card_drops": "5"})
    assert len(pictures) == 1


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--executable", type=Path, default=EXECUTABLE, help="the game to test (default: the 32-bit Linux build)")
    parser.add_argument("--out", type=Path, default=OUT, help=f"where the runs are kept (default: {OUT})")
    arguments = parser.parse_args()
    if not shutil.which("Xvfb"):
        sys.exit("test_launcher.py: needs Xvfb (apt install xvfb)")
    out = arguments.out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with Screen() as screen, ThreadPoolExecutor(3) as pool:
        program = Program(arguments.executable.resolve(), out, screen)
        for done in [pool.submit(test, program) for test in (keyboard, finger, menus)]:
            done.result()
    print(f"launcher: keyboard, finger and menus passed; pictures in {out}")


if __name__ == "__main__":
    main()
