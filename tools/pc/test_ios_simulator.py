#!/usr/bin/env python3
"""The iPhone's game, opened and played by touch in Apple's simulator (notes/iphone.md).

A Mac with Xcode runs it (.github/workflows/ios.yml does). The game is the simulator's build, which is the device's but
for the system it is linked for:

    python3 tools/pc/build_arm64.py --target ios-simulator --build tmp/pc/ios-simulator --release
    python3 tools/pc/package_ios.py --simulator
    python3 tools/pc/torneio/testes/disco_de_mentira.py --celular disco.bin     (needs a 32-bit Linux build)
    python3 tools/pc/test_ios_simulator.py --disc disco.bin [--runtime 18.6] [--only touch]        (needs Pillow)

The disc is a stand-in: it has what the program reads of the game's, and no picture, sound or text of it.

The fingers, the home gesture and what is asked of the system's own screens (the file picker, the share sheet, the
keyboard) are WebDriverAgent's (Appium's, BSD licence), a program put in the simulator beside the game, which takes
commands over HTTP; nothing of it is in the game. Where a finger goes is what the game says of itself with
MEMORIES_TRACE=window: a panel's widgets (panel.c), the menus' rows (menu.c) and the touch controls (sdl.c). That each
one arrived there is the game's word too (MEMORIES_TRACE=input).

Each stage starts the game anew and tells what it found wrong; one that fails does not stop the others. What each saw
is kept in --out: the game's words (console.txt), pictures, and the tree of the system's screens (.xml)."""
import argparse
import json
import os
import plistlib
import re
import shlex
import shutil
import subprocess
import sys
import threading
import time
import traceback
import urllib.error
import urllib.request
import xml.etree.ElementTree as ElementTree
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "tools/pc"), str(ROOT / "tools/pc/pt"), str(ROOT / "tools/pc/torneio/testes")]

from PIL import Image, ImageChops, ImageStat    # noqa: E402

import build_ios_mods       # noqa: E402
import check_ui             # noqa: E402
import fetch_tools          # noqa: E402
import historia             # noqa: E402
import jogar                # noqa: E402
import package_ios          # noqa: E402
import yfm_control          # noqa: E402

APP = ROOT / "tmp/pc-release/ios-simulator/stage" / package_ios.APP
OUT = ROOT / "tmp/pc/ios-simulator-test"
GAME = package_ios.BUNDLE
DRIVER = "com.facebook.WebDriverAgentRunner.xctrunner"
DRIVER_ARCHIVE = ("https://github.com/appium/appium-ios/releases/download/appium-webdriveragent@17.5.1/"
                  "WebDriverAgentRunner-Build-Sim-arm64.zip",
                  "f6d37716a568a0ae36a4487182de527ea3340c2641604dc7d9e7ca7c6f592861")
DRIVER_LICENCE = "github.com/appium/WebDriverAgent, BSD"
DRIVER_PROGRAM = "WebDriverAgentRunner-Runner"
GAME_PROGRAM = package_ios.TARGETS["ios-simulator"]["executable"]
DISC_NAME, OTHER_NAME = "yfm-disco.bin", "yfm-outra-coisa.bin"  # as the Files app shows them
PORTUGUESE = {english: words for english, words, _ in check_ui.read_pairs()}
# The system's own words, in the two languages it may be in.
ON_THE_PHONE = ("No Meu iPhone", "No meu iPhone", "Neste iPhone", "On My iPhone")
BROWSE, OPEN, CLOSE = ("Explorar", "Browse"), ("Abrir", "Open"), ("Fechar", "Close")
GIVE_UP = ("Cancelar", "Cancel", *CLOSE)   # (a cross, on iOS 26)


class Problem(Exception):
    """What a stage expected and did not see."""


def pt(english):
    return PORTUGUESE.get(english, english)


def run(command, timeout=120, check=True, **how):
    """A command's output; a Problem with its words when it fails or does not end in time."""
    said = shlex.join(map(str, command))[:300]
    try:
        done = subprocess.run(list(map(str, command)), capture_output=True, timeout=timeout, **how)
    except subprocess.TimeoutExpired:
        raise Problem(f"{said}: no end in {timeout} s") from None
    except FileNotFoundError:
        if check:
            raise Problem(f"{said}: no such program here") from None
        return ""
    if check and done.returncode:
        words = (done.stderr + done.stdout).decode(errors="replace").strip()
        raise Problem(f"{said}: ended with {done.returncode}: {words[-600:]}")
    return done.stdout.decode(errors="replace")


def clone(source, target):
    """A copy that takes no room where the disk can share it (APFS)."""
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    if sys.platform != "darwin" or subprocess.run(["cp", "-c", source, target], capture_output=True).returncode:
        shutil.copyfile(source, target)


# --- the simulator ---------------------------------------------------------------------------------------------------

class Simulator:
    """An iPhone of this test's own, made for it and removed after it."""

    def __init__(self, out, language="pt-BR"):
        self.out, self.language, self.udid, self.data, self.version = out, language, None, None, ""

    def simctl(self, *arguments, timeout=600, **how):
        """(A simulator just made is slow for its first minutes, on a Mac that is GitHub's: any command may take one or two.)"""
        return run(["xcrun", "simctl", *arguments], timeout=timeout, **how)

    def make(self, device, runtime):
        known = json.loads(self.simctl("list", "-j", timeout=300))
        runtimes = sorted((r for r in known["runtimes"] if r.get("isAvailable") and r["name"].startswith("iOS")),
                          key=lambda r: tuple(int(n) for n in r["version"].split(".")))
        fitting = [r for r in runtimes if runtime in ("newest", "oldest") or (r["version"] + ".").startswith(runtime + ".")]
        if not fitting:
            sys.exit(f"no iOS {runtime} simulator here; there are: {', '.join(r['version'] for r in runtimes) or 'none'}")
        types = {t["name"]: t["identifier"] for t in known["devicetypes"]}
        tries = []
        for system in fitting if runtime == "oldest" else reversed(fitting):
            models = [t["name"] for t in system.get("supportedDeviceTypes", [])]
            pros = sorted((n for n in models if re.fullmatch(r"iPhone \d+ Pro", n)), key=lambda n: int(n.split()[1]), reverse=True)
            tries += [(name != device, system, name) for name in dict.fromkeys([device] * (not models or device in models) + pros)]
        # The model asked for, on the first system that takes it (some are for one new model alone), or else a system's own
        # newest Pro: what matters of it is the island and three pixels a point.
        for _, chosen, name in sorted(tries, key=lambda one: one[0]):
            if name not in types:
                continue
            try:
                self.udid = self.simctl("create", "YFM Brasil test", types[name], chosen["identifier"], timeout=300).strip()
                break
            except Problem as problem:
                print(f"  {name} on iOS {chosen['version']}: {problem}", flush=True)
        else:
            sys.exit(f"no simulator of {device}, or of another iPhone Pro, can be made with iOS {runtime}")
        self.libraries(chosen)
        self.name, self.version = name, chosen["version"]
        devices = json.loads(self.simctl("list", "-j", "devices", timeout=300))["devices"]
        self.data = Path(next(d["dataPath"] for group in devices.values() for d in group if d["udid"] == self.udid))
        return f"{name}, iOS {self.version}"

    def libraries(self, runtime):
        """The cache of that system's libraries, made before anything starts in it: without it each program loads them all by
        itself, and the first ones with a window take many minutes to open."""
        began, words = time.monotonic(), ""
        for name in filter(None, (runtime.get("buildversion"), runtime["identifier"], "--all")):
            command = ["xcrun", "simctl", "runtime", "dyld_shared_cache", "update", name]
            try:
                done = subprocess.run(command, capture_output=True, text=True, timeout=2400)
            except (OSError, subprocess.TimeoutExpired) as error:
                print(f"simulator: no cache of its libraries: {error}", flush=True)
                return
            if not done.returncode:
                print(f"simulator: the cache of its libraries ({name}): {time.monotonic() - began:.0f} s", flush=True)
                return
            words = (done.stderr + done.stdout).strip()
        print(f"simulator: no cache of its libraries: {words[-1500:]}", flush=True)

    def warm(self, program="com.apple.Preferences"):
        """A program of the system's opened first: how long this simulator takes to open one."""
        began = time.monotonic()
        try:
            self.simctl("launch", self.udid, program, timeout=1500)
            print(f"simulator: {program} opened in {time.monotonic() - began:.0f} s", flush=True)
            self.simctl("terminate", self.udid, program, check=False)
        except Problem as problem:
            print(f"simulator: {problem}\n{self.silence(program, program.rsplit('.')[-1])}", flush=True)

    def silence(self, bundle, program):
        """What this Mac has to say of a program in the simulator that says nothing: what keeps the Mac busy, where the
        program's main thread is, and the system's own words about it."""
        said = ["(nothing) The busiest programs here:"]
        said += run(["ps", "-Aro", "pcpu,etime,comm"], check=False).splitlines()[1:9]
        lines = run(["ps", "-Aww", "-o", "pid,stat,etime,command"], check=False).splitlines()
        its = [line.split(None, 3) for line in lines if f"/{program}.app/{program}" in line and "simctl" not in line]
        said.append(f"{program} is not running" if not its else
                    f"{program} is process {its[0][0]} ({its[0][1]}, for {its[0][2]}), and its main thread is here:")
        if its:
            try:
                stack = run(["sample", its[0][0], "1", "-mayDie"], timeout=60, check=False).partition("Call graph:")[2]
            except Problem as problem:
                stack = str(problem)
            said += stack.partition("\n\n")[0].split(" Thread_")[1 if " Thread_" in stack else 0].splitlines()[:70]
        said.append("The system's words about it:")
        try:
            words = self.simctl("spawn", self.udid, "log", "show", "--last", "4m", "--style", "compact", "--predicate",
                                f'eventMessage CONTAINS "{bundle}" OR process == "{program}"', timeout=180, check=False)
        except Problem as problem:
            words = str(problem)
        said += words.splitlines()[:12] + ["..."] + words.splitlines()[12:][-25:]
        return "\n".join("      | " + line.rstrip()[:230] for line in said)

    def boot(self):
        """Start it, in the player's language: their phone is in Portuguese, and so are the system's own screens there.

        The language is written where the simulator keeps its settings, while it is off. The system's own command for it,
        `defaults` by `simctl spawn`, had no end in two minutes in an iOS 27.2 just started."""
        settings = self.data / "Library/Preferences/.GlobalPreferences.plist"
        wanted = {"AppleLanguages": [self.language], "AppleLocale": self.language.replace("-", "_")}

        def known():
            try:
                return plistlib.loads(settings.read_bytes())
            except (OSError, plistlib.InvalidFileException):
                return {}

        for again in (False, True):
            if again:  # its first start wrote a new phone's settings over them
                self.simctl("shutdown", self.udid)
            settings.parent.mkdir(parents=True, exist_ok=True)
            settings.write_bytes(plistlib.dumps({**known(), **wanted}, fmt=plistlib.FMT_BINARY))
            began = time.monotonic()
            self.simctl("bootstatus", self.udid, "-b", timeout=1500)
            speaks = known().get("AppleLanguages", ["?"])[0]
            print(f"simulator: started{' again' if again else ''} in {time.monotonic() - began:.0f} s, in {speaks}", flush=True)
            if speaks == self.language:
                break

    def install(self, app):
        self.app = app
        self.simctl("install", self.udid, app, timeout=600)

    def container(self):
        """The game's own folder on this Mac's disk; its Documents are the player's."""
        return Path(self.simctl("get_app_container", self.udid, GAME, "data").strip())

    def files(self):
        """The folder the Files app shows as On My iPhone, made when that app first opens."""
        opened = False
        for _ in range(90):
            for metadata in (self.data / "Containers/Shared/AppGroup").glob("*/.com.apple.mobile_container_manager.metadata.plist"):
                try:
                    group = plistlib.loads(metadata.read_bytes()).get("MCMMetadataIdentifier")
                except (OSError, plistlib.InvalidFileException):
                    continue
                if group == "group.com.apple.FileProvider.LocalStorage":
                    folder = metadata.parent / "File Provider Storage"
                    folder.mkdir(exist_ok=True)
                    if opened:
                        self.simctl("terminate", self.udid, "com.apple.DocumentsApp", check=False)
                    return folder
            if not opened:
                self.simctl("launch", self.udid, "com.apple.DocumentsApp")
                opened = True
            time.sleep(1)
        raise Problem("the simulator made no folder for On My iPhone")

    def picture(self, path):
        """The screen as it is, upright as the phone is held; what went wrong, or None."""
        try:
            self.simctl("io", self.udid, "screenshot", "--type=png", "--mask=black", path, timeout=60)
        except Problem as problem:
            return str(problem)
        return None

    def remove(self):
        if self.udid:
            self.simctl("shutdown", self.udid, check=False, timeout=300)
            self.simctl("delete", self.udid, check=False, timeout=300)


def colours(path):
    """How many colours a picture has, looked at small: a blank screen has one or two."""
    with Image.open(path) as picture:
        small = picture.convert("RGB").resize((320, 320))
    return len(small.getcolors(320 * 320))


# --- the fingers -----------------------------------------------------------------------------------------------------

class Driver:
    """WebDriverAgent, by its HTTP commands."""

    def __init__(self, simulator, port):
        self.simulator, self.port, self.session, self.process, self.app, self.command = simulator, port, None, None, None, None
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))  # this computer's own

    def start(self):
        folder = ROOT / "tmp/pc/tools/webdriveragent" / DRIVER_ARCHIVE[1][:16]
        self.app = folder / f"{DRIVER_PROGRAM}.app"
        if not self.app.is_dir():
            fetch_tools.unpack(fetch_tools.download(*DRIVER_ARCHIVE), str(folder))
        self.simulator.install(self.app)
        for name, command in (("simctl", self.as_a_program()), ("xcodebuild", self.as_a_test())):
            began, self.command = time.monotonic(), command
            try:
                self.launch()
                print(f"fingers: WebDriverAgent ({DRIVER_LICENCE}), by {name}, in {time.monotonic() - began:.0f} s", flush=True)
                return
            except Problem as problem:
                print(f"fingers: not by {name}: {problem}", flush=True)
                self.end()
        raise Problem("WebDriverAgent did not start")

    def as_a_program(self):
        """Opened like any other app, as Appium does."""
        return ["xcrun", "simctl", "launch", "--console", "--terminate-running-process", self.simulator.udid, DRIVER]

    def as_a_test(self):
        """Run as Xcode runs a test, with that Xcode's own libraries for it."""
        path, platform = self.simulator.out / "driver.xctestrun", "__PLATFORMS__/iPhoneSimulator.platform/Developer"
        libraries = {"DYLD_FRAMEWORK_PATH": f"{platform}/Library/Frameworks", "DYLD_LIBRARY_PATH": f"{platform}/usr/lib"}
        path.write_bytes(plistlib.dumps({
            "WebDriverAgentRunner": {
                "TestHostPath": str(self.app), "TestBundlePath": "__TESTHOST__/PlugIns/WebDriverAgentRunner.xctest",
                "TestHostBundleIdentifier": DRIVER, "ProductModuleName": "WebDriverAgentRunner", "IsUITestBundle": True,
                "IsXCTRunnerHostedTestBundle": True, "EnvironmentVariables": {"USE_PORT": str(self.port)},
                "TestingEnvironmentVariables": libraries, "UITargetAppEnvironmentVariables": libraries},
            "__xctestrun_metadata__": {"FormatVersion": 1}}))
        return ["xcodebuild", "test-without-building", "-xctestrun", str(path), "-destination", f"id={self.simulator.udid}",
                "-derivedDataPath", str(self.app.parent / "run")]

    def end(self):
        if self.process and self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(30)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()

    def launch(self):
        log = open(self.simulator.out / "driver.txt", "ab")
        self.process = subprocess.Popen(self.command, stdout=log, stderr=subprocess.STDOUT,
                                        env=dict(os.environ, SIMCTL_CHILD_USE_PORT=str(self.port)))
        log.close()
        self.session = None
        deadline, why = time.monotonic() + 240, ""
        while time.monotonic() < deadline:
            try:
                self.call("GET", "/status", timeout=10)
                return
            except Problem as problem:
                why = str(problem)
            if self.process.poll() is not None:
                break
            time.sleep(1)
        words = (self.simulator.out / "driver.txt").read_text(encoding="utf-8", errors="replace").strip().splitlines()
        raise Problem(f"WebDriverAgent did not answer ({why}); its last words:\n" +
                      "\n".join("      | " + line[:240] for line in words[-15:]) + "\n" + self.simulator.silence(DRIVER, DRIVER_PROGRAM))

    def call(self, method, path, body=None, timeout=90):
        request = urllib.request.Request(f"http://127.0.0.1:{self.port}{path}", method=method,
                                         data=None if body is None else json.dumps(body).encode(),
                                         headers={"Content-Type": "application/json"})
        try:
            with self.opener.open(request, timeout=timeout) as answer:
                return json.loads(answer.read() or b"{}").get("value")
        except urllib.error.HTTPError as error:
            said = error.read().decode(errors="replace")
            try:
                value = json.loads(said)["value"]
                said = f"{value.get('error')}: {value.get('message')}"
            except (ValueError, KeyError, TypeError, AttributeError):
                pass
            raise Problem(f"driver: {method} {path}: {said[:500]}") from None
        except (OSError, ValueError) as error:
            raise Problem(f"driver: {method} {path}: {type(error).__name__}: {error}") from None

    def ask(self, method, path, body=None, timeout=90):
        """A command on whatever program is in front, in this test's session."""
        if self.session is None:
            asked = {"capabilities": {"alwaysMatch": {"shouldWaitForQuiescence": False, "waitForIdleTimeout": 0,
                                                      "shouldTerminateApp": False}, "firstMatch": [{}]}}
            self.session = self.call("POST", "/session", asked, timeout=120)["sessionId"]
            # A game is never still: nothing here waits for it to be.
            self.call("POST", f"/session/{self.session}/appium/settings",
                      {"settings": {"waitForIdleTimeout": 0, "animationCoolOffTimeout": 0}})
        try:
            return self.call(method, f"/session/{self.session}{path}", body, timeout)
        except Problem as problem:
            if "invalid session id" in str(problem):
                self.session = None
            raise

    def size(self):
        size = self.ask("GET", "/window/size")
        return float(size["width"]), float(size["height"])

    def tap(self, x, y):
        self.ask("POST", "/wda/tap", {"x": x, "y": y})

    def hold(self, x, y, seconds):
        self.ask("POST", "/wda/touchAndHold", {"x": x, "y": y, "duration": seconds}, timeout=60 + seconds)

    def together(self, places, seconds):
        """One finger on each place, down and up at once."""
        self.ask("POST", "/actions", {"actions": [
            {"type": "pointer", "id": f"finger{n}", "parameters": {"pointerType": "touch"},
             "actions": [{"type": "pointerMove", "duration": 0, "x": x, "y": y}, {"type": "pointerDown", "button": 0},
                         {"type": "pause", "duration": int(seconds * 1000)}, {"type": "pointerUp", "button": 0}]}
            for n, (x, y) in enumerate(places)]}, timeout=60 + seconds)

    def draw(self, start, to, seconds=0.6):
        """One finger down on a place, drawn to another and lifted there."""
        self.ask("POST", "/actions", {"actions": [
            {"type": "pointer", "id": "finger0", "parameters": {"pointerType": "touch"},
             "actions": [{"type": "pointerMove", "duration": 0, "x": start[0], "y": start[1]}, {"type": "pointerDown", "button": 0},
                         {"type": "pause", "duration": 100},
                         {"type": "pointerMove", "duration": int(seconds * 1000), "x": to[0], "y": to[1]},
                         {"type": "pause", "duration": 200}, {"type": "pointerUp", "button": 0}]}]}, timeout=60 + seconds)

    def home(self):
        self.call("POST", "/wda/homescreen", {})

    def keys(self, words):
        self.ask("POST", "/wda/keys", {"value": list(words)})

    def turn(self, orientation):
        self.ask("POST", "/orientation", {"orientation": orientation})

    def tree(self, path=None):
        """What the screen in front has, as its accessibility tells it: [{"type", "name", "label", "value", ...}]."""
        text = self.ask("GET", "/source", timeout=180)
        if path:
            path.write_text(text, encoding="utf-8")
        try:
            root = ElementTree.fromstring(text)
        except ElementTree.ParseError as error:
            raise Problem(f"driver: a tree that is no XML: {error}") from None
        return [dict(node.attrib, type=node.tag.replace("XCUIElementType", "")) for node in root.iter()]

    def front(self, most=600):
        """What the screen in front has that shows and has a name, in a line: for a log read without the pictures."""
        try:
            tree = self.tree()
        except Problem as problem:
            return f"not told ({problem})"
        named = [(e["type"], e.get("label") or e.get("name")) for e in tree if e.get("visible") == "true" and e["type"] != "Key"]
        return ", ".join(dict.fromkeys(f"{kind} {name[:40]!r}" for kind, name in named if name))[:most] or "nothing with a name"

    def press(self, words, kinds=(), whole=False):
        """The first thing on the screen with one of these words pressed; 0 when there is none."""
        how = "==" if whole else "CONTAINS[c]"
        named = " OR ".join(f"label {how} {json.dumps(w, ensure_ascii=False)} OR name {how} {json.dumps(w, ensure_ascii=False)}"
                            for w in words)
        predicate = f"({named}) AND visible == 1"
        if kinds:
            predicate += " AND (" + " OR ".join(f"type == 'XCUIElementType{k}'" for k in kinds) + ")"
        found = self.ask("POST", "/elements", {"using": "predicate string", "value": predicate}, timeout=120) or []
        for element in found:
            identity = next(iter(element.values()))
            try:
                self.ask("POST", f"/element/{identity}/click", {})
                return 1
            except Problem as problem:
                if "stale" not in str(problem) and "not visible" not in str(problem):
                    raise
        return 0

    def alert(self):
        """The words of the notice in front, or None."""
        try:
            return self.ask("GET", "/alert/text")
        except Problem as problem:
            if "no such alert" in str(problem) or "modal dialog" in str(problem).lower():
                return None
            raise


# --- one start of the game -------------------------------------------------------------------------------------------

PLACE = re.compile(r'(?:(menu|row|button) "([^"]*)"|([\w-]+))=(-?\d+),(-?\d+)')


class Play:
    """The game started once: its words as they come, and the fingers put where they say."""

    def __init__(self, phone, folder, environment=None, label="console", trace="window,input,menu"):
        self.phone, self.folder, self.lines, self.offset, self.rest = phone, folder, [], 0, b""
        self.console = folder / f"{label}.txt"
        self.size, self.window, self.unaim, self.pictures = None, None, None, 0
        variables = {"MEMORIES_NO_LOG_FILE": "1", "MEMORIES_TRACE": trace, **(environment or {})}
        with open(self.console, "wb") as log:
            self.process = subprocess.Popen(
                ["xcrun", "simctl", "launch", "--console", "--terminate-running-process", phone.simulator.udid, GAME],
                stdout=log, stderr=subprocess.STDOUT,
                env=dict(os.environ, **{f"SIMCTL_CHILD_{name}": str(value) for name, value in variables.items()}))
        phone.playing = self

    # What it says.

    def read(self):
        with open(self.console, "rb") as log:
            log.seek(self.offset)
            new = log.read()
        self.offset += len(new)
        *whole, self.rest = (self.rest + new).split(b"\n")
        self.lines += [line.decode(errors="replace").rstrip("\r") for line in whole]
        return len(self.lines)

    def last_words(self, count=12):
        self.read()
        if not self.lines:
            return self.phone.simulator.silence(GAME, GAME_PROGRAM)
        return "\n".join("      | " + line[:240] for line in self.lines[-count:])

    def wait(self, pattern, seconds=60, since=0, what=""):
        """The first line from `since` on that has the pattern: its match. A Problem past the time, or at the game's end."""
        wanted, at, deadline = re.compile(pattern), since, time.monotonic() + seconds
        while True:
            ended = self.process.poll() is not None
            self.read()
            for at in range(at, len(self.lines)):
                found = wanted.search(self.lines[at])
                if found:
                    return found
            at = len(self.lines)
            if ended or time.monotonic() > deadline:
                raise Problem(f"{what or pattern}: not said " + (f"before the game ended ({self.process.returncode})" if ended
                              else f"in {seconds} s") + f"; its last words:\n{self.last_words()}")
            time.sleep(0.1)

    def said(self, pattern):
        """The last line with the pattern, its match, or None."""
        self.read()
        return next((found for found in map(re.compile(pattern).search, reversed(self.lines)) if found), None)

    def told(self, kind, since=0):
        """[(kind, name, x, y)] as the last line of a sort has them: "panel", "menu" (whose line comes in parts) or "touch"."""
        line = re.compile({"panel": r"panel widgets()():(.*)", "menu": r"menu widgets (\d+)/(\d+):(.*)",
                           "touch": r"touch controls()():(.*)"}[kind])
        self.read()
        parts = []
        for found in filter(None, map(line.search, reversed(self.lines[since:]))):
            if not parts and found[1] != found[2]:   # its last part is still to come: the line before it stands
                continue
            parts.insert(0, found[3])
            if found[1] in ("", "1"):
                break
        return [(a or kind, b if a else c, int(x), int(y)) for a, b, c, x, y in PLACE.findall("".join(parts))]

    def places(self, kind, need=(), seconds=30, since=0):
        """{name: (x, y)} as it is told, once all of `need` are there."""
        deadline = time.monotonic() + seconds
        while True:
            places = {name: (x, y) for _, name, x, y in self.told(kind, since)}
            if places and all(name in places for name in need):
                return places
            if self.process.poll() is not None or time.monotonic() > deadline:
                missing = [name for name in need if name not in places]
                raise Problem(f"no place told for {', '.join(missing) or kind} (there are: {', '.join(places) or 'none'}); "
                              f"the game's last words:\n{self.last_words()}")
            time.sleep(0.1)

    def controls(self, need, seconds=120, since=0):
        """The places of the touch controls once the game itself is up: from `since` on for one that is behind a panel. They
        come with a player's first touch, which presses nothing (View > Touch controls > Automatic): one in the middle of the
        screen, the same place whichever way the phone is held."""
        deadline = time.monotonic() + seconds
        self.wait(r"panel closed" if since else r"layout \d+x\d+ logical", seconds, since, "the game's own picture")
        wide, high = self.phone.driver.size()
        while not self.told("touch", since) and time.monotonic() < deadline:
            self.alive("waiting for the touch controls")
            self.phone.driver.tap(wide / 2, high / 2)
            soon = time.monotonic() + 5
            while not self.told("touch", since) and time.monotonic() < soon:
                time.sleep(0.2)
        return self.places("touch", need, max(1, deadline - time.monotonic()), since)

    def rows(self):
        """The rows the open menu shows, the submenu's alone when one is open: [(name, x, y)], from the top."""
        rows = [(name, x, y) for kind, name, x, y in self.told("menu") if kind == "row"]
        return [row for row in rows if row[1] == rows[-1][1]]

    # What is seen.

    def look(self, name, tree=False, blank=False):
        """A picture kept, and the system's tree with it; a Problem for a blank one, unless it may be."""
        self.pictures += 1
        path = self.folder / f"{self.console.stem}-{self.pictures:02}-{name}.png"
        wrong = self.phone.simulator.picture(path)
        if wrong:
            self.phone.note(f"no picture of {name}: {wrong[:200]}")
        elif not blank and colours(path) < 6:
            raise Problem(f"the screen is blank: {path.name}")
        return self.phone.driver.tree(path.with_suffix(".xml")) if tree else None

    def same(self, name, shot):
        """The game's picture on the screen, held against the frame the game drew (a shot): a Problem for another one."""
        path = self.folder / f"{self.console.stem}-{name}.png"
        wrong = self.phone.simulator.picture(path)
        if wrong:
            raise Problem(f"no picture of {name}: {wrong}")
        window = self.said(r"layout (\d+)x(\d+) logical -> (\d+)x(\d+) pixels")
        place = self.said(r"picture (\d+)x(\d+) at (-?\d+),(-?\d+)")
        if not window or not place:
            raise Problem(f"the game did not say where its picture is; its last words:\n{self.last_words()}")
        width, height = int(window[3]), int(window[4])
        wide, high, x, y = (int(n) * (width / int(window[1])) for n in place.groups())
        with Image.open(shot) as drawn, Image.open(path) as screen:
            drawn, screen = drawn.convert("RGB"), screen.convert("RGB")
            # Where the frame has something: the stand-in disc's are mostly black.
            there = drawn.convert("L").point(lambda level: 255 if level > 24 else 0)
            if ImageStat.Stat(there).mean[0] < 1:
                raise Problem(f"the game's own frame is blank: {Path(shot).name}")
            off = {}
            for turn in (0, 90, 180, 270):   # the screen's picture is upright, as the phone is not
                held = screen.rotate(turn, expand=True)
                if (held.width > held.height) != (width > height):
                    continue
                held = held.resize((width, height)).crop((round(x), round(y), round(x + wide), round(y + high)))
                off[turn] = sum(ImageStat.Stat(ImageChops.difference(held.resize(drawn.size, Image.BOX), drawn), there).mean) / 3
        turn = min(off, key=off.get)
        self.phone.note(f"{name}: the picture is {off[turn]:.0f} of 255 away from the game's own frame, turned {turn} "
                        f"({', '.join(f'{value:.0f} at {angle}' for angle, value in off.items() if angle != turn)})")
        if off[turn] > 30 or self.phone.turn not in (None, turn):
            raise Problem(f"{name}: the picture on the screen is not the one the game drew ({off[turn]:.0f} of 255 away, turned "
                          f"{turn}): {path.name}, {Path(shot).name}")
        self.phone.turn = turn

    # The fingers. A place is in the window's pixels, as the game tells them.

    def measure(self):
        """The window's size in pixels, and the screen's in the driver's points."""
        layout = self.wait(r"layout (\d+)x(\d+) logical", 120, what="the window's size")
        found = self.said(r"layout (\d+)x(\d+) logical") or layout
        self.window = int(found[1]), int(found[2])
        self.size = self.phone.driver.size()

    def aims(self):
        """How the driver's points may be the window's pixels: by its own turn, or by the phone's held upright."""
        width, height = self.window
        long_side, short_side = max(self.size), min(self.size)
        scale = max(width, height) / long_side
        wide, high = width / scale, height / scale

        def place(at):   # an upright phone's points, turned either way
            return {"as shown": at, "turned left": (short_side - at[1], at[0]), "turned right": (at[1], long_side - at[0]),
                    "upside down": (wide - at[0], high - at[1])}
        return scale, place

    def aim(self, taken=()):
        """Which way it is: told by one tap where nothing is."""
        if self.unaim:
            return
        self.measure()
        scale, place = self.aims()
        width, height = self.window

        def seen(at, way):   # where in the window a driver's place is, for each way
            x, y = at
            long_side, short_side = max(self.size), min(self.size)
            back = {"as shown": (x, y), "turned left": (y, short_side - x), "turned right": (long_side - y, x),
                    "upside down": (width / scale - x, height / scale - y)}[way]
            return back[0] * scale, back[1] * scale

        ways = ("as shown", "turned left", "turned right", "upside down")

        def room(at):        # how far from anything the finger is, whichever way it goes
            return min((abs(x - a) + abs(y - b) for way in ways for x, y in [seen(at, way)] for a, b in taken), default=1e9)
        short = min(self.size)
        tries = [(short * a / 10, short * b / 10) for a in range(1, 10) for b in range(1, 10)]
        at = max(tries, key=room)
        since = self.read()
        self.phone.driver.tap(*at)
        landed = self.wait(r"finger -?\d+ down at (-?\d+),(-?\d+)", 20, since, "a first finger on the window")
        landed = int(landed[1]), int(landed[2])
        self.wait(r"finger -?\d+ up at", 10, since, "that finger going up")
        off = {way: max(abs(x - landed[0]), abs(y - landed[1])) for way in ways for x, y in [seen(at, way)]}
        way = min(off, key=off.get)
        if off[way] > 4 * scale:
            raise Problem(f"a finger at {at} of {self.size} came to {landed} of {self.window}: no way of holding the phone has it so")
        self.unaim = lambda x, y: place((x / scale, y / scale))[way]
        self.phone.note(f"window {width}x{height}, {scale:g} pixels a point, the driver's places {way}")

    def tap(self, place, what="", last=False):
        """A finger down and up on a place, seen by the game where it was meant.

        A press that brings a screen of the system's over the game takes the finger from it: cancelled, not lifted. Of the
        `last` press the game may say nothing at all: it is already waiting for the answer to the system's notice."""
        self.aim()
        for again in range(2):
            since = self.read()
            self.phone.driver.tap(*self.unaim(*place))
            deadline = time.monotonic() + 15
            while last and time.monotonic() < deadline:
                if self.process.poll() is not None or self.phone.driver.alert():
                    return since
                time.sleep(0.5)
            try:
                came = self.wait(r"finger -?\d+ down at (-?\d+),(-?\d+)", 15, since, f"a finger on {what or place}")
                if not last:
                    self.wait(r"finger -?\d+ (?:up|cancelled) at", 10, since, f"the finger off {what or place}")
                break
            except Problem:
                if again or self.process.poll() is not None:
                    raise
        if max(abs(int(came[1]) - place[0]), abs(int(came[2]) - place[1])) > 8:
            raise Problem(f"a finger meant for {what} at {place} came to {came[1]},{came[2]}")
        return since

    def draw(self, start, to, what=""):
        """A finger drawn from one place to another."""
        self.aim()
        since = self.read()
        self.phone.driver.draw(self.unaim(*start), self.unaim(*to))
        self.wait(r"finger -?\d+ up at", 15, since, f"the finger off {what or to}")

    def ended(self, seconds, what):
        """The game's end waited for: its exit code."""
        try:
            return self.process.wait(seconds)
        except subprocess.TimeoutExpired:
            raise Problem(f"{what}: the game still runs after {seconds} s; its last words:\n{self.last_words()}") from None

    def alive(self, what):
        if self.process.poll() is not None:
            raise Problem(f"{what}: the game ended ({self.process.returncode}); its last words:\n{self.last_words(25)}")

    def end(self):
        driver = self.phone.driver.process
        if isinstance(sys.exc_info()[1], Problem) and driver and driver.poll() is None:
            self.phone.note(f"on the screen when it went wrong: {self.phone.driver.front()}")
        if self.process.poll() is None:
            self.phone.simulator.simctl("terminate", self.phone.simulator.udid, GAME, check=False)
            try:
                self.process.wait(20)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()

    def number(self):
        """The game's process here: a simulator's programs are this Mac's."""
        found = self.said(re.escape(GAME) + r": (\d+)")
        return int(found[1]) if found else None


class Phone:
    """What the stages are given: the simulator with the game in it, the fingers, and the disc."""

    def __init__(self, simulator, driver, disc):
        self.simulator, self.driver, self.disc, self.playing, self.notes = simulator, driver, disc, None, []
        self.turn = None   # how the pictures of the screen are turned (Play.same)

    def note(self, words):
        self.notes.append(words)

    def documents(self):
        return self.simulator.container() / "Documents"

    def fresh(self, disc=True, **settings):
        """A player's folder with nothing in it but, if asked, the disc's image, and the opening left out: the stand-in
        disc has no movie, and the game would wait for its first picture for good. `settings` go in settings.txt too."""
        folder = self.documents()
        for entry in folder.iterdir() if folder.is_dir() else ():
            shutil.rmtree(entry) if entry.is_dir() and not entry.is_symlink() else entry.unlink()
        if disc:
            clone(self.disc, folder / "game/rpg-yfm.bin")
            (folder / "settings.txt").write_text("".join(f"{name}={value}\n" for name, value in
                                                         {"skip_intro": 1, **settings}.items()), encoding="utf-8")
        return folder

    def settings(self):
        try:
            lines = (self.documents() / "settings.txt").read_text(encoding="utf-8", errors="replace").splitlines()
        except FileNotFoundError:
            return {}
        return dict(line.split("=", 1) for line in lines if "=" in line and not line.startswith("#"))

    def expect(self, wanted, seconds=10):
        """settings.txt with these values, before long."""
        deadline = time.monotonic() + seconds
        while True:
            have = self.settings()
            wrong = {name: have.get(name) for name, value in wanted.items() if have.get(name) != value}
            if not wrong:
                return
            if time.monotonic() > deadline:
                raise Problem(f"settings.txt has {wrong} and not {({n: wanted[n] for n in wrong})}")
            time.sleep(0.2)

    def control(self, folder, environment=None, label="control", settings=None, trace="window,input,menu"):
        """The game started for the control channel (yfm_control.py), with its window on the screen."""
        return Controlled(self, folder, environment or {}, label, settings or {}, trace)


class Controlled(jogar.Partida):
    """The tournament tests' player (jogar.py) on a game in the simulator: `play` has its words and the fingers."""
    originais = True

    def __init__(self, phone, folder, environment, label, settings, trace):   # (not the desktop's: it starts no program itself)
        self.command_timeout, self._hung, self.executable = 180, "", APP
        self.out = folder.resolve()
        self.symbols, self._located, self.frame, self.vblank, self._buffer = yfm_control.guest_addresses(), {}, 0, 0, b""
        self.port, self._log, self.no_escuro = yfm_control.free_port(), None, []
        (folder / f"{label}-user").mkdir(exist_ok=True)
        file = folder / f"{label}-settings.txt"
        if not file.exists():
            file.write_text("".join(f"{name}={value}\n" for name, value in
                                    {"language": 6, "card_drops": 5, "skip_intro": 1, **settings}.items()), encoding="utf-8")
        self.play = Play(phone, folder, {
            "MEMORIES_CONTROL": self.port, "MEMORIES_CONTROL_WAIT": -1, "MEMORIES_DETERMINISTIC": 1, "MEMORIES_NO_AUDIO": 1,
            "MEMORIES_WATCHDOG": 0, "MEMORIES_LAUNCHER": 0, "MEMORIES_NO_GAMEPAD": 1, "MEMORIES_DISC": phone.disc,
            "MEMORIES_SETTINGS": file.resolve(), "MEMORIES_USER_DIR": (folder / f"{label}-user").resolve(), **environment},
            label, trace)
        self.process, self.log_path = self.play.process, self.play.console
        self.connection = self._connect(300)
        if not self.connection:
            raise Problem(f"the game never opened its control channel; its last words:\n{self.play.last_words()}")
        self._game_itself = False
        self.info()

    def talking(self):
        """To a scene where someone the edition brings talks, and shows his face."""
        seen, look = historia.quem_fala()
        self.comecar(cena=historia.CENA_DO_PALACIO, marcas=[0x20, 0x26, 0x6F])
        historia.seguir(self, [], ate=lambda g: look(g) or seen)
        self.step(30)


# --- the stages ------------------------------------------------------------------------------------------------------

def notice(play, english, button, name, seconds=60):
    """A notice of the system's with these words, or their Portuguese, read and answered."""
    driver, deadline, seen, either = play.phone.driver, time.monotonic() + seconds, None, (pt(english), english)
    while time.monotonic() < deadline:
        play.alive(f"waiting for the notice {english!r}")
        seen = driver.alert()
        if seen and any(words in seen for words in either):
            break
        time.sleep(0.5)
    else:
        play.look(name + "-missing", tree=True, blank=True)
        raise Problem(f"no notice with {pt(english)!r} (there was: {seen!r})")
    play.look(name, tree=True)
    if not driver.press([pt(button), button], ["Button"], whole=True):
        raise Problem(f"the notice {seen!r} has no button {pt(button)!r}")
    return seen


def row(play, name):
    """The place of an open menu's row, the list drawn up by a finger until it shows."""
    seen = []
    while True:
        time.sleep(0.7)
        rows = play.rows()
        for word, x, y in rows:
            if word == name:
                return x, y
        if len(rows) < 2 or rows in seen:
            play.look("no-row", blank=True)
            raise Problem(f"the menu has no row {name!r}; it has: {', '.join(dict.fromkeys(r[0] for s in [*seen, rows] for r in s)) or 'none'}")
        seen.append(rows)
        play.draw(rows[-1][1:], rows[0][1:], "the menu's list")


def opened(play, *names):
    """The menu opened by its button and its rows pressed, one after another: how many lines the game had said by the last."""
    since = play.tap(play.places("touch", ["menu"], 120)["menu"], "menu")
    for name in names:
        time.sleep(0.7)
        bar = play.places("menu")
        since = play.tap(bar[name] if name in ("File", "Video", "Audio", "Game", "View", "Debug", "Help") else row(play, name), name)
    return since


def answer(play, english, since, name=None, seconds=60, last=False):
    """A button of the game's own notice pressed, in the language the menus are in."""
    deadline = time.monotonic() + seconds
    while True:
        there = play.places("menu", (), seconds, since)
        for words in (pt(english), english):
            if words in there:
                if name:
                    play.look(name)
                return play.tap(there[words], english, last)
        if time.monotonic() > deadline:
            play.look("no-notice", blank=True)
            raise Problem(f"no notice of the game's with a button {pt(english)!r}; there are: {', '.join(there)}")
        play.alive(f"waiting for {english!r}")
        time.sleep(0.2)


def given_up(play, name, seconds=90):
    """The system's file picker waited for, looked at and left with nothing chosen. The first one of a simulator just made
    is a blank screen for a while."""
    driver, began = play.phone.driver, time.monotonic()
    while not any(e["type"] == "Button" and e.get("visible") == "true" and {e.get("name"), e.get("label")} & set(GIVE_UP)
                  for e in driver.tree()):
        play.alive("waiting for the file picker")
        if time.monotonic() - began > seconds:
            play.look(name + "-missing", tree=True, blank=True)
            raise Problem(f"the file picker did not come in {seconds} s, or has no button to give up")
        time.sleep(0.5)
    took = time.monotonic() - began
    if took > 5:
        play.phone.note(f"the file picker came in {took:.0f} s")
    time.sleep(2)
    play.look(name, tree=True)
    if not driver.press(GIVE_UP, ["Button"], whole=True):
        raise Problem("the file picker's button to give up could not be pressed")


def choose(play, file, seconds=150):
    """The system's file picker, by touch, to a file in On My iPhone."""
    driver, deadline, since, turn = play.phone.driver, time.monotonic() + seconds, play.read(), 0
    stem = file.rsplit(".", 1)[0]
    while time.monotonic() < deadline:
        turn += 1
        play.alive(f"choosing {file}")
        tree = play.look(f"picker-{turn}", tree=True, blank=True)
        shown = [e for e in tree if e.get("visible") == "true"]
        words = {w for e in shown for w in (e.get("name"), e.get("label")) if w}
        if any(stem in w for w in words):
            driver.press([stem], ["Cell", "StaticText", "Button", "Image", "Icon"])
            for _ in range(20):
                if play.said(r"a file was chosen") and any("a file was chosen" in line for line in play.lines[since:]):
                    return
                time.sleep(0.5)
            driver.press(OPEN, ["Button"], whole=True)   # a picker that wants its choice confirmed
        elif any(w in ON_THE_PHONE for e in shown if e["type"] in ("Cell", "StaticText") for w in (e.get("name"), e.get("label"))) \
                and driver.press(ON_THE_PHONE, ["Cell"]):
            pass
        elif not driver.press(BROWSE, ["Button"], whole=True):
            pass
        time.sleep(1.5)
    raise Problem(f"{file} could not be chosen in the file picker in {seconds} s: the pictures and trees say what it showed")


def first_run(phone, folder):
    """A phone that has just had the game put on it: the welcome, a file that is not the disc, the disc, the launcher."""
    documents, files = phone.fresh(disc=False), phone.simulator.files()
    clone(phone.disc, files / DISC_NAME)
    (files / OTHER_NAME).write_bytes(bytes(300 * 2352))
    play = Play(phone, folder)
    try:
        welcome, pick = "Welcome to Forbidden Memories Recompiled", "Choose disc image..."
        notice(play, welcome, pick, "welcome", 120)
        given_up(play, "picker")
        notice(play, welcome, pick, "welcome-again")
        choose(play, OTHER_NAME)
        notice(play, "Unable to use this ROM", "OK", "not-the-disc")
        notice(play, welcome, pick, "welcome-after")
        choose(play, DISC_NAME)
        play.wait(r"taken in as .*/game/rpg-yfm\.bin", 300, what="the disc's image taken in")
        play.places("panel", ["play", "quit"], 180)
        time.sleep(1)
        play.look("launcher")
        image = documents / "game/rpg-yfm.bin"
        if image.stat().st_size != phone.disc.stat().st_size:
            raise Problem(f"the image taken in has {image.stat().st_size} bytes, the disc {phone.disc.stat().st_size}")
        left = [p.name for p in (phone.simulator.container() / "tmp").rglob("*.bin")]
        if left:
            raise Problem(f"the picker's copy is still there: {left}")
        size = (files / DISC_NAME).stat().st_size
        if size != phone.disc.stat().st_size:
            raise Problem("the file the player chose was changed")
    finally:
        play.end()


def launcher(phone, folder):
    """The launcher, its panels and the keyboard, by touch; then the game under the touch controls."""
    phone.fresh()
    play = Play(phone, folder)
    try:
        at = play.places("panel", ["play", "level-next", "drops-5", "speed-200", "language", "mods", "controls", "quit"], 180)
        safe = play.said(r"panel: safe area (.*)")
        phone.note(f"safe area {safe[1] if safe else 'not told'}")
        time.sleep(1)
        play.look("launcher")
        play.aim(at.values())
        # 13 is My Difficulty, listed after the first (src/pc/cards/ai_levels.c).
        for name, wanted in (("level-next", {"difficulty": "13"}), ("drops-5", {"card_drops": "5"}), ("speed-200", {"speed": "200"})):
            play.tap(play.places("panel", [name])[name], name)
            phone.expect(wanted)
        since = play.tap(play.places("panel", ["language"])["language"], "language")
        time.sleep(1)
        play.look("languages")
        play.tap(play.places("panel", ["close-list"], since=since)["close-list"], "close-list")
        time.sleep(1)

        since = play.tap(play.places("panel", ["mods"])["mods"], "mods")
        play.wait(r"panel Mods shown", 20, since)
        at = play.places("panel", ["search", "close", "first-row"], since=since)
        time.sleep(1)
        play.look("mods")
        play.tap(at["search"], "search")
        keyboard(play, True)
        play.look("keyboard", tree=True)
        phone.driver.keys("tor")
        time.sleep(2)
        play.look("searched")
        phone.driver.keys("\n")   # its return key puts it away: it is over the lower half of the screen, the buttons with it
        keyboard(play, False)
        since = play.tap(play.places("panel", ["close"])["close"], "close")
        play.places("panel", ["play"], since=since)

        since = play.tap(play.places("panel", ["controls"])["controls"], "controls")
        play.wait(r"panel Controls shown", 20, since)
        at = play.places("panel", ["cancel"], since=since)
        time.sleep(1)
        play.look("controls")
        since = play.tap(at["cancel"], "cancel")
        at = play.places("panel", ["play"], since=since)

        since = play.tap(at["play"], "play")
        play.wait(r"launcher: play", 30, since)
        at = play.controls(["up", "cross", "start", "menu"], 120, since)
        for seconds in (3, 10, 20):
            time.sleep(seconds)
            play.alive("the game's first half minute")
            play.look("game", blank=True)   # (the stand-in disc has no picture for it)
        renderer = play.said(r"OpenGL ES renderer (.*)") or play.said(r"SDL fallback renderer (.*)")
        phone.note(f"renderer: {renderer[1] if renderer else 'not told'}")
        for line in play.lines:
            if re.search(r"no audio device|no font|cannot be shown|no window for", line):
                phone.note(line.strip()[:200])
        play.tap(at["start"], "start")
        number = play.number()
        if number:
            kilobytes = run(["ps", "-o", "rss=", "-p", number], check=False).strip()
            print_out = run(["footprint", "-p", number], check=False, timeout=60)
            counted = re.search(r"Footprint: (.+?) \(", print_out)
            phone.note(f"memory: {int(kilobytes or 0) // 1024} MB resident, footprint {counted[1] if counted else 'not told'}")
        play.alive("after the touches")
    finally:
        play.end()


def touch(phone, folder):
    """Every button of the touch controls held by a finger, and two at once: what the game itself reads of them. In both
    of the controls' styles."""
    wrong = []
    for style, name in enumerate(("game", "simple")):
        try:
            touched(phone, folder, style, name)
        except Problem as problem:
            wrong.append(f"{name}: {problem}")
    if wrong:
        raise Problem("; ".join(wrong))


def touched(phone, folder, style, name):
    game = phone.control(folder, label=name, settings={"touch_style": style, "touch_controls": 1})
    try:
        game.menu()
        game.step(30)
        play = game.play
        at = play.places("touch", ["up", "down", "left", "right", "triangle", "circle", "cross", "square", "l1", "l2", "r1", "r2",
                                   "select", "start"], 60)
        play.look("controls", blank=True)
        play.aim(at.values())

        def held(gesture):
            """The buttons the game reads as held while a gesture lasts."""
            wrong, bits = [], 0

            def go():
                try:
                    gesture()
                except Problem as problem:
                    wrong.append(problem)
            finger = threading.Thread(target=go)
            finger.start()
            while finger.is_alive():
                game.step(2)
                bits |= game.u16("gInput_awPadHeld")
            game.step(6)
            if wrong:
                raise wrong[0]
            if game.u16("gInput_awPadHeld"):
                raise Problem(f"after the finger went up the game still reads {game.u16('gInput_awPadHeld'):04x}")
            return bits

        # The game has the pad's two bytes the other way round.
        bit = {name: value >> 8 | (value & 0xFF) << 8 for name, value in yfm_control.BUTTONS.items()}
        wrong = []
        for name in ("up", "down", "left", "right", "triangle", "circle", "cross", "square", "l1", "l2", "r1", "r2", "select", "start"):
            bits = held(lambda: phone.driver.hold(*play.unaim(*at[name]), 0.8))
            if bits != bit[name]:
                wrong.append(f"a finger on {name} is {bits:04x} to the game, not {bit[name]:04x}")
        both = held(lambda: phone.driver.together([play.unaim(*at["right"]), play.unaim(*at["cross"])], 1.0))
        if both != bit["right"] | bit["cross"]:
            wrong.append(f"fingers on right and cross at once are {both:04x} to the game")
        play.look("after", blank=True)
        if wrong:
            raise Problem("; ".join(wrong))
        game.quit()
    finally:
        game.play.end()


def away(phone, folder):
    """The game left for the home screen and come back to, while it plays and with a panel open."""
    # The stand-in disc has no pictures: with the buttons that the program draws, a game that came back black is seen.
    phone.fresh(touch_style=1)
    play = Play(phone, folder)
    try:
        at = play.places("panel", ["play"], 180)
        play.aim(at.values())
        for label, seconds in (("panel", 4), ("game", 12)):
            play.look(label)
            since = play.read()
            phone.driver.home()
            play.wait(r"app in the background", 30, since, f"the {label} sent to the background")
            play.look(f"{label}-home", blank=True)
            time.sleep(seconds)
            back = play.read()
            phone.simulator.simctl("launch", phone.simulator.udid, GAME)
            play.wait(r"app in the foreground", 30, back, f"the {label} back in front")
            time.sleep(2)
            play.look(f"{label}-back")
            play.alive(f"back in front with the {label}")
            if label == "panel":
                since = play.tap(play.places("panel", ["play"])["play"], "play")
                play.controls(["start"], 120, since)
                time.sleep(6)
            else:
                play.tap(play.places("touch", ["start"])["start"], "start")
        time.sleep(3)
        play.alive("after the way back")
    finally:
        play.end()


def menus(phone, folder):
    """The game's menus by touch, the system's screens they open (the picker and the share sheet), and a replay recorded and
    then played by the game's next start."""
    phone.fresh()
    play = Play(phone, folder, {"MEMORIES_LAUNCHER": "0"})

    def closed(what):
        """The system's screen gone: the game has the front again."""
        for _ in range(30):
            if not any(e["type"] in ("Sheet", "Cell", "NavigationBar") for e in phone.driver.tree()):
                return
            time.sleep(0.5)
        raise Problem(f"{what} did not go away")
    try:
        at = play.controls(["menu", "start"], 240)
        time.sleep(5)
        play.aim(at.values())
        opened(play)
        time.sleep(0.7)
        play.look("menu")
        play.tap(row(play, "Import saves..."), "Import saves...")
        given_up(play, "import")
        closed("the file picker")

        opened(play, "Game", "Record replay")
        time.sleep(5)
        since = opened(play, "Game", "Stop recording")
        since = answer(play, "Share", since, "replay-saved")
        play.wait(r"to the share sheet", 30, since)
        time.sleep(4)
        tree = play.look("share", tree=True)
        replays = list((phone.documents() / "replays").glob("*.yfmreplay"))
        if not replays:
            raise Problem("no replay was kept in replays/")
        phone.note(f"a replay of {replays[0].stat().st_size // 1024} KB")
        words = {w for e in tree for w in (e.get("name"), e.get("label")) if w}
        if not any(replays[0].stem in w for w in words):   # (without its .yfmreplay, on iOS 26)
            phone.note(f"the share sheet does not name the replay; it has: {', '.join(sorted(words))[:300]}")
        if not phone.driver.press(CLOSE, ["Button"]):
            raise Problem("the share sheet did not come, or has no button to close it")
        closed("the share sheet")
        play.look("after-share", blank=True)

        opened(play)
        time.sleep(0.7)
        since = play.tap(play.places("menu")["File"], "File")   # its own title puts an open menu away...
        play.places("touch", ["menu"], since=since)             # ...and the touch controls are back

        opened(play, "My replays")
        time.sleep(0.7)
        play.look("my-replays")
        listed = next((r for r in play.rows() if re.match(r"\d{4}-\d\d-\d\d ", r[0])), None)   # each by its date
        if not listed:
            raise Problem(f"the replay is not listed; there are: {', '.join(r[0] for r in play.rows()) or 'none'}")
        since = play.tap(listed[1:], listed[0])
        since = answer(play, "Play", since, "my-replay")
        answer(play, "Restart and play", since, "restart-and-play", last=True)
        closed_by_player(play)
    finally:
        play.end()
    play = Play(phone, folder, label="replayed")
    try:
        play.wait(r"replay: playing .*\.yfmreplay", 180, what="the replay, by the game's next start")
        play.wait(r"replay: the recording ends at VBlank \d+", 300)
        checked = play.wait(r"replay: (\d+ frames checked: .*)", 30)[1]
        play.look("replayed", blank=True)
        phone.note(f"played back: {checked}")
        if "all as recorded" not in checked:
            raise Problem("the replay did not go as it was recorded")
        # The log has the end's last sentence as the player reads it. This one never chose a language: it is Portuguese.
        end = play.wait(r"Replay finished: (.*)", 30, what="the replay's end")[1]
        if "O que for salvo agora" not in end:
            raise Problem(f"the replay's end is not told in Portuguese to who never chose a language: {end}")
    finally:
        play.end()


def keyboard(play, up, seconds=20):
    """The system's keyboard waited for, or its going away."""
    deadline = time.monotonic() + seconds
    while any(e["type"] == "Keyboard" for e in play.phone.driver.tree()) != up:
        if time.monotonic() > deadline:
            play.look("keyboard-" + ("missing" if up else "still-there"), tree=True, blank=True)
            raise Problem("a finger on the search field brought no keyboard" if up else "the keyboard did not go away")
        time.sleep(1)


def closed_by_player(play):
    """The notice that the game has to be opened again, and its end."""
    notice(play, "Open the game again", "Close the game", "open-again", 40)
    play.phone.note(f"closed for a restart (simctl ended with {play.ended(30, 'after Close the game')})")


def again(phone, folder):
    """Changes that need the game to start again, a language and a mod: the notice, the game's end, and the next start, which
    goes past the launcher and has the change."""
    phone.fresh()

    def start(label, launcher=False):
        """The game up to where it is played."""
        play, since = Play(phone, folder, label=label, trace="window,input,menu,mods"), 0
        try:
            if launcher:
                at = play.places("panel", ["play"], 180)
                play.aim(at.values())
                since = play.tap(at["play"], "play")
            at = play.controls(["menu", "start"], 180, since)
            if not launcher and play.said(r"panel Launcher shown"):
                raise Problem("the launcher came up, though the game had only to go on")
            time.sleep(4)
            play.aim(at.values())
        except Exception:
            play.end()
            raise
        return play

    play = start("language", launcher=True)
    try:
        since = opened(play, "Game", "Language", "Español")
        play.look("asked")
        answer(play, "Restart now", since, last=True)   # (in English: the menus have no Spanish)
        closed_by_player(play)
        phone.expect({"language": "5"})
    finally:
        play.end()
    play = start("mod")
    try:
        play.wait(r"language: Español from", 1, what="the game in Spanish")
        play.look("in-spanish", blank=True)
        since = opened(play, "Game", "Mods")
        play.tap(play.places("panel", ["search", "first-row"], since=since)["search"], "search")
        keyboard(play, True)
        phone.driver.keys("cartas novas")   # its cards are read as the game starts
        time.sleep(2)
        since = play.tap(play.places("panel", ["first-row"])["first-row"], "first-row")   # its own page, on a phone
        keyboard(play, False)
        play.tap(play.places("panel", ["toggle"], since=since)["toggle"], "toggle")
        for name in ("staged", "asked"):   # the change; then what applying it costs, and a second yes to that
            time.sleep(1)
            play.look(name)
            play.tap(play.places("panel", ["apply"])["apply"], "apply", last=name == "asked")
        closed_by_player(play)
        phone.expect({"mod.cartas-novas": "0"})
    finally:
        play.end()
    play = start("after")
    try:
        play.look("without-the-mod", blank=True)
        phone.expect({"language": "5", "mod.cartas-novas": "0"})
    finally:
        play.end()


def renewed(phone, folder):
    """The app put over itself, as renewing its signature does every seven days: the player's files stay, and the game finds
    its disc among them even if the system has given the app's folder another name."""
    documents = phone.fresh()
    # As the file picker's choice leaves it: a whole path, here one of a folder that is no more.
    before = documents.parent.with_name("00000000-0000-0000-0000-000000000000") / "Documents/game/rpg-yfm.bin"
    (documents / "disc-path.txt").write_text(str(before), encoding="utf-8")
    play = Play(phone, folder, label="before")
    try:
        at = play.places("panel", ["play", "speed-200"], 180)
        play.aim(at.values())
        play.tap(at["speed-200"], "speed-200")
        phone.expect({"speed": "200"})
    finally:
        play.end()

    def files(folder):
        return {str(p.relative_to(folder)): p.stat().st_size if p.stat().st_size > 1 << 24 else p.read_bytes()
                for p in folder.rglob("*") if p.is_file()}
    had = files(documents)
    phone.simulator.install(phone.simulator.app)
    phone.driver.end()      # it does not outlive the program it was looking at
    phone.driver.launch()
    now = phone.documents()
    phone.note(f"installed again: the app's folder is {'the same' if now == documents else 'another one'}, with {len(had)} files")
    if files(now) != had:
        raise Problem(f"the player's files are not what they were: {sorted(had)}, and now {sorted(files(now))}")
    play = Play(phone, folder, label="after")
    try:
        at = play.places("panel", ["play"], 180)   # the launcher, and no welcome: that one asks for the disc
        play.aim(at.values())
        since = play.tap(at["play"], "play")
        play.controls(["menu"], 180, since)
        play.look("after", blank=True)
        phone.expect({"speed": "200"})
    finally:
        play.end()


def states(phone, folder):
    """A save state taken, gone back to, and opened by another start of the game, whose code is somewhere else."""
    game = phone.control(folder, label="first", trace="state,window")
    try:
        game.menu()
        game.goto("duel", opponent=3, deck="1-40")
        game.step(200)
        state = game.save("duel.state")
        base = game.shot("first.png")
        game.step(150)
        wanted = game.hash()
        game.load("duel.state")
        game.step(149)   # one frame into it
        if game.hash() != wanted:
            game.step(1)
            if game.hash() != wanted:
                raise Problem("the game went another way after its own state was opened again")
        phone.note(f"a state of {state.stat().st_size // 1024} KB")
        game.play.look("duel", blank=True)
        game.quit()
    finally:
        game.play.end()
    game = phone.control(folder, label="second", trace="state,window")
    try:
        game.menu()
        game.load("duel.state")
        game.shot("second.png")
        if (folder / "second.png").read_bytes() != Path(base).read_bytes():
            phone.note("the pictures of the state in the two starts are not the same: see first.png and second.png")
        game.step(149)
        found = game.hash()
        if found != wanted:
            game.step(1)
            found = game.hash()
        if found != wanted:
            raise Problem("a state opened by another start of the game goes another way")
        game.play.look("duel", blank=True)
        game.quit()
    finally:
        game.play.end()


def drawn(phone, folder, wanted, more=None):
    """The game's picture on the screen, as the game drew it, at the console's resolution and at four times it."""
    wrong = []
    for scale in (1, 4):
        label = f"{scale}x"
        game = phone.control(folder, more, label=label, settings={"internal_scale": scale})
        try:
            game.talking()
            renderer = game.play.said(r"(OpenGL ES|SDL fallback) renderer (.*)")
            renderer = renderer[0] if renderer else "no renderer told"
            phone.note(renderer)
            if wanted not in renderer:
                wrong.append(f"{label}: not drawn by {wanted}: {renderer}")
            game.play.same(label, game.shot(f"{label}-frame.png"))
            began = time.monotonic()
            game.step(300)
            phone.note(f"{label}: {300 / (time.monotonic() - began):.0f} frames a second, as fast as it goes here")
            game.quit()
        except Problem as problem:
            wrong.append(str(problem))
        finally:
            game.play.end()
    if wrong:
        raise Problem("; ".join(wrong))


def opengl_es(phone, folder):
    """The way a picture is drawn on a phone: OpenGL ES 3."""
    drawn(phone, folder, "OpenGL ES renderer")


def metal(phone, folder):
    """The way it is drawn on a system that has OpenGL ES no more: SDL's own renderer, by Metal."""
    drawn(phone, folder, "SDL fallback renderer metal", {"MEMORIES_GLES": "0"})


def built_in(phone, folder):
    """The code mods linked into the program, each turned on: the game runs with it and does not complain."""
    wrong = []
    for mod in [folder.name for folder, _ in build_ios_mods.code_mods()]:
        game = None
        try:
            game = phone.control(folder, {"MEMORIES_MOD_" + mod.upper().replace("-", "_"): "1"}, label=mod, trace="mods,window")
            game.menu()
            game.goto("duel", opponent=3, deck="1-40")
            game.step(240)
            game.play.read()
            said = [line for line in game.play.lines if mod in line]
            if not said:
                wrong.append(f"{mod}: the program says nothing of it")
            bad = [line for line in said if re.search(r"cannot|failed|could not|not loaded|missing", line)]
            if bad:
                wrong.append(f"{mod}: {bad[0].strip()[:300]}")
            game.play.look("duel", blank=True)
            game.quit()
        except (Problem, yfm_control.ControlError, yfm_control.GameHung, TimeoutError) as error:
            wrong.append(f"{mod}: {error}")
        finally:
            if game:
                game.play.end()
    if wrong:
        raise Problem("; ".join(wrong))


def turned(phone, folder):
    """The phone turned over: the same screen the other way up, its buttons where they are told."""
    phone.fresh()
    play = Play(phone, folder)
    try:
        at = play.places("panel", ["play", "speed-200", "speed-100"], 180)
        play.aim(at.values())
        for orientation, name in (("UIA_DEVICE_ORIENTATION_LANDSCAPERIGHT", "right"), ("LANDSCAPE", "left"), ("PORTRAIT", "upright")):
            try:
                phone.driver.turn(orientation)
            except Problem as problem:   # held upright: the phone turns and the game does not, which the driver takes ill
                if orientation != "PORTRAIT" or "Unable To Rotate Device" not in str(problem):
                    raise
            time.sleep(3)
            play.alive(f"turned {name}")
            play.look(name)
            safe = play.said(r"panel: safe area (.*)")
            phone.note(f"{name}: safe area {safe[1] if safe else 'not told'}")
            play.unaim = None
            play.aim(play.places("panel", ["play"]).values())
            play.tap(play.places("panel", ["speed-200"])["speed-200"], "speed-200")
            phone.expect({"speed": "200"})
            play.tap(play.places("panel", ["speed-100"])["speed-100"], "speed-100")
            phone.expect({"speed": "100"})
    finally:
        play.end()


def program(phone, folder, window):
    """A program of this Mac that is the game in the simulator, for the scripts that start one (yfm_control.py). Its window
    is drawn by Metal: the simulator's OpenGL ES is the processor's work, some ten pictures a second."""
    path = folder / "game-in-the-simulator"
    path.write_text(f"""#!/bin/sh
# {GAME} in the simulator {phone.simulator.udid}, with this program's MEMORIES_* variables
{'unset MEMORIES_HEADLESS; export MEMORIES_GLES=0' if window else ''}
export MEMORIES_NO_LOG_FILE=1
for name in $(env | sed -n 's/^\\(MEMORIES_[A-Z0-9_]*\\)=.*/\\1/p'); do
    eval "export SIMCTL_CHILD_$name=\\"\\$$name\\""
done
exec xcrun simctl launch --console --terminate-running-process {phone.simulator.udid} {GAME}
""", encoding="utf-8")
    path.chmod(0o755)
    return path


def played(phone, folder, *proofs, window=True, minutes=40):
    """tools/pc/torneio/testes/jogar.py on this game."""
    kept = folder / ("-".join(proofs) or "all")
    command = [sys.executable, ROOT / "tools/pc/torneio/testes/jogar.py", program(phone, folder, window), "--celular", "--disco", phone.disc,
               "--de-uma-vez", "1", "--guardar", kept, "--paciencia", "240"]
    for proof in proofs:
        command += ["--so", proof]
    began = time.monotonic()
    said = run(command, timeout=minutes * 60, check=False)
    (folder / f"{kept.name}.txt").write_text(said, encoding="utf-8")
    for line in said.splitlines():
        phone.note(line.strip()[:220])
    phone.note(f"{(time.monotonic() - began) / 60:.1f} minutes")
    if "ERRADO" in said or "certo" not in said:
        raise Problem("the tournament's own checks found something wrong, or did not run")


def tournament(phone, folder):
    """The whole tournament and its prizes, and the new cards' effects in one duel, played to the end by a program: with no
    window, for the time it takes."""
    played(phone, folder, "tudo", "efeitos", window=False)


def saves(phone, folder):
    """The game saved and gone on from, and a duel lost, with the window on the screen."""
    played(phone, folder, "salvar", "perder")


STAGES = {"first-run": first_run, "launcher": launcher, "touch": touch, "menus": menus, "away": away, "again": again,
          "renewed": renewed, "turned": turned, "opengl-es": opengl_es, "metal": metal, "states": states, "built-in": built_in, "saves": saves,
          "tournament": tournament}
NO_FINGERS = {"opengl-es", "metal", "states", "built-in", "saves", "tournament"}   # what goes on without the driver
# The stages shared out, for as many Macs at once (.github/workflows/ios.yml).
PARTS = {"start": ("first-run", "launcher", "touch", "turned"), "menus": ("menus", "away", "again", "renewed"),
         "pictures": ("opengl-es", "metal", "states", "built-in"), "duels": ("saves", "tournament")}
assert sorted(name for part in PARTS.values() for name in part) == sorted(STAGES)


def crashes(since):
    """The system's reports of the game or the driver crashing after a moment. (A simulator's own programs crash at times.)"""
    folder = Path.home() / "Library/Logs/DiagnosticReports"
    return [p for p in folder.glob("*.ips") if p.name.startswith((GAME_PROGRAM + "-", DRIVER_PROGRAM + "-")) and
            p.stat().st_mtime >= since] if folder.is_dir() else []


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--disc", type=Path, required=True, help="the stand-in disc's image")
    parser.add_argument("--app", type=Path, default=APP, help=f"the game's simulator build (default: {APP.relative_to(ROOT)})")
    parser.add_argument("--out", type=Path, default=OUT, help="where what was seen is kept")
    parser.add_argument("--runtime", default="newest", help='the iOS version, such as 18.6; "newest" or "oldest" of this Mac\'s')
    parser.add_argument("--device", default="iPhone 16 Pro", help="the model")
    parser.add_argument("--only", action="append", choices=STAGES, help="this stage alone (may be repeated)")
    parser.add_argument("--skip", action="append", choices=STAGES, default=[], help="all but this one (may be repeated)")
    parser.add_argument("--part", choices=PARTS, help="one part of the stages: " + "; ".join(f"{p}: {', '.join(s)}" for p, s in PARTS.items()))
    parser.add_argument("--port", type=int, default=8100, help="WebDriverAgent's port")
    parser.add_argument("--keep", action="store_true", help="leave the simulator there afterwards")
    options = parser.parse_args()
    if not options.disc.is_file():
        parser.error(f"no file {options.disc}")
    if not (options.app / "Info.plist").is_file():
        parser.error(f"no game at {options.app}: build and package it (above)")
    stages = options.only or [name for name in (PARTS[options.part] if options.part else STAGES) if name not in options.skip]
    out = options.out.resolve()
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    simulator = Simulator(out)
    driver = Driver(simulator, options.port)
    phone, results, fingers = Phone(simulator, driver, options.disc.resolve()), [], None
    try:
        print(f"simulator: {simulator.make(options.device, options.runtime)}", flush=True)
        began = time.monotonic()
        simulator.boot()
        simulator.install(options.app.resolve())
        print(f"simulator: up, with the game in it, in {time.monotonic() - began:.0f} s", flush=True)
        simulator.warm()
        try:
            if set(stages) <= NO_FINGERS:
                raise Problem("no stage here needs them")
            driver.start()
        except Problem as problem:
            fingers = str(problem)
            print(f"fingers: none: {problem}", flush=True)
        for name in stages:
            folder, began, since, wrong = out / name, time.monotonic(), time.time(), None
            folder.mkdir()
            phone.notes, phone.playing = [], None
            try:
                if fingers and name not in NO_FINGERS:
                    raise Problem("not tried without the driver")
                STAGES[name](phone, folder)
            except (Problem, yfm_control.ControlError, yfm_control.GameHung, TimeoutError) as error:
                wrong = str(error)
            except Exception:   # a mistake of this script's: told as one, and the other stages go on
                wrong = traceback.format_exc()
            if wrong and phone.playing:
                simulator.picture(folder / "at-the-end.png")
            for report in crashes(since):
                shutil.copy(report, folder)
                wrong = (wrong + "\n" if wrong else "") + f"a program crashed: {report.name}"
            if driver.process and driver.process.poll() is not None and not fingers:   # it died with something: for the next stage
                try:
                    driver.launch()
                except Problem as problem:
                    fingers = str(problem)
            seconds = time.monotonic() - began
            results.append({"stage": name, "wrong": wrong, "notes": phone.notes, "seconds": round(seconds)})
            print(f"{'WRONG' if wrong else 'right'}  {name} ({seconds:.0f} s)" + "".join(f"\n       {n}" for n in phone.notes) +
                  (f"\n    -> {wrong}" if wrong else ""), flush=True)
    finally:
        driver.end()
        if not options.keep:
            simulator.remove()
    (out / "results.json").write_text(json.dumps({"device": getattr(simulator, "name", ""), "ios": simulator.version, "stages": results},
                                                 ensure_ascii=False, indent=1), encoding="utf-8")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as page:
            page.write(f"### {getattr(simulator, 'name', '')}, iOS {simulator.version}\n\n| stage | | s |\n|---|---|---|\n")
            for r in results:
                words = (r["wrong"] or "").split("\n")[0][:200].replace("|", "\\|")
                page.write(f"| {r['stage']} | {'**wrong**: ' + words if r['wrong'] else 'right'} | {r['seconds']} |\n")
    failed = [r["stage"] for r in results if r["wrong"]]
    print(f"\niOS {simulator.version}: {len(results) - len(failed)} of {len(results)} stages right" +
          (f"; wrong: {', '.join(failed)}" if failed else ""), flush=True)
    return 1 if failed or not results else 0


if __name__ == "__main__":
    sys.exit(main())
