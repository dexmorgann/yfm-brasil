#!/usr/bin/env python3
"""Check the iPhone's package (package_ios.py), on any computer.

    python3 tools/pc/test_package_ios.py                         # the packager, over a made-up program
    python3 tools/pc/test_package_ios.py --archive <file.ipa>    # a real package
"""

import argparse
import hashlib
import json
import plistlib
import re
import shutil
import struct
import tempfile
import uuid
import zipfile
from pathlib import Path, PurePosixPath

import package_ios
from build_config import IOS_MINIMUM, ROOT
from build_game32 import VERSION_PATTERN
from package_macos import inspect_binary, shipped_mod_files

EXECUTABLE = "memories-ios"
LOAD_DYLIB, LOAD_WEAK_DYLIB, LOAD_SEGMENT, LOAD_SIGNATURE = 0xC, 0x80000018, 0x19, 0x1D


def libraries(data):
    """{library: whether the program starts without it} of a Mach-O executable."""
    offset, found = 32, {}
    for _ in range(struct.unpack_from("<I", data, 16)[0]):
        command, size = struct.unpack_from("<II", data, offset)
        if command in (LOAD_DYLIB, LOAD_WEAK_DYLIB):
            start = offset + struct.unpack_from("<I", data, offset + 8)[0]
            found[data[start:offset + size].split(b"\0", 1)[0].decode()] = command == LOAD_WEAK_DYLIB
        offset += size
    return found


def signing_room(data):
    """The bytes free between a program's load commands and its first section, None once it is signed.
    Whoever installs the app signs it, with one more command of 16 bytes."""
    offset, places = 32, []
    count, size = struct.unpack_from("<II", data, 16)
    for _ in range(count):
        command, length = struct.unpack_from("<II", data, offset)
        if command == LOAD_SIGNATURE:
            return None
        if command == LOAD_SEGMENT:
            sections = struct.unpack_from("<I", data, offset + 64)[0]
            places += [struct.unpack_from("<I", data, offset + 72 + 80 * index + 48)[0] for index in range(sections)]
        offset += length
    return min(filter(None, places)) - (32 + size)   # one with no bytes in the file is at 0


def picture(data):
    """(width, height, whether it has transparency) of a PNG."""
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR", "not a PNG"
    width, height, _, colour = struct.unpack_from(">IIBB", data, 16)
    return width, height, colour in (4, 6) or b"tRNS" in data


def check_information(info, manifest):
    """What iOS and the installers go by."""
    assert info["CFBundleIdentifier"] == "org.yfmrecompilado.game" and info["CFBundleDisplayName"] == "YFM Brasil"
    assert info["CFBundleExecutable"] == EXECUTABLE and info["CFBundlePackageType"] == "APPL"
    assert info["CFBundleSupportedPlatforms"] == ["iPhoneOS"] and info["LSRequiresIPhoneOS"] is True
    assert info["MinimumOSVersion"] == IOS_MINIMUM and info["UIRequiredDeviceCapabilities"] == ["arm64"]
    assert info["UISupportedInterfaceOrientations"] == [
        "UIInterfaceOrientationLandscapeLeft", "UIInterfaceOrientationLandscapeRight"]
    # The whole screen, its own resolution and all of its frames.
    assert info["UIRequiresFullScreen"] and "UILaunchScreen" in info and info["CADisableMinimumFrameDurationOnPhone"]
    # The game's folder in the Files app, where the disc's image goes in.
    assert info["UIFileSharingEnabled"] and info["LSSupportsOpeningDocumentsInPlace"]
    asks = [key for key in info if key.endswith("UsageDescription")]
    assert not asks, f"the app would ask for the player's leave: {asks}"
    assert (info["CFBundleShortVersionString"], info["CFBundleVersion"]) == package_ios.versions(manifest["version"])


def check_archive(path):
    """The .ipa's own checks; its Info.plist and build.json."""
    name, digest = path.name, hashlib.sha256(path.read_bytes()).hexdigest()
    checksum = path.with_name(name + ".sha256").read_text(encoding="ascii").split()
    assert checksum == [digest, name], f"{name}: SHA-256 does not match its external checksum"
    root = f"Payload/{package_ios.APP}"
    with zipfile.ZipFile(path) as archive:
        assert archive.testzip() is None, f"{name}: ZIP CRC failure"
        entries = archive.infolist()
        names = [entry.filename for entry in entries]
        assert len(names) == len(set(names)), "archive contains duplicate paths"
        for index, entry in enumerate(entries):
            item = PurePosixPath(entry.filename)
            assert entry.filename.isascii() and "\\" not in entry.filename and not item.is_absolute() and \
                ".." not in item.parts, f"unsafe path: {entry.filename!r}"
            mode = entry.external_attr >> 16
            wanted = 0o040755 if entry.is_dir() else 0o100755 if item.name == EXECUTABLE else None
            assert mode == wanted if wanted else mode & 0o170000 == 0o100000 and mode & 0o400, \
                f"{entry.filename}: mode {mode:o}"
            # An installer may make no folder that is not an entry before what is in it.
            parent = item.parent.as_posix()
            assert parent == "." or parent + "/" in names[:index], f"{entry.filename} comes before its folder"

        mods = shipped_mod_files()
        expected = {"Info.plist", "PkgInfo", EXECUTABLE, "LICENSE.txt", "build.json", "AppIcon60x60@2x.png",
                    "AppIcon60x60@3x.png", *(f"languages/{language}.txt" for language in package_ios.LANGUAGES),
                    *(f"licenses/{license}" for license in package_ios.LICENSES), *(mod.as_posix() for mod in mods)}
        files = {entry.filename.removeprefix(root + "/") for entry in entries if not entry.is_dir()}
        assert files == expected, (f"contents differ; missing={sorted(expected - files)}, "
                                   f"unexpected={sorted(files - expected)}")
        assert not [file for file in files if file.endswith((".dylib", ".o", ".c", ".h", ".bin", ".mobileprovision"))]

        def read(relative):
            return archive.read(f"{root}/{relative}")

        info, manifest = plistlib.loads(read("Info.plist")), json.loads(read("build.json"))
        check_information(info, manifest)
        assert read("PkgInfo") == b"APPL????"
        for icon, side in (("AppIcon60x60@2x.png", 120), ("AppIcon60x60@3x.png", 180)):
            assert picture(read(icon)) == (side, side, False), f"{icon}: not a whole square of {side} pixels"
        assert info["CFBundleIcons"]["CFBundlePrimaryIcon"]["CFBundleIconFiles"] == ["AppIcon60x60"]

        program = read(EXECUTABLE)
        assert manifest["binary_sha256"] == hashlib.sha256(program).hexdigest(), "not the program that was built"
        assert manifest["system"] == "iOS" and manifest["minimum_ios"] == IOS_MINIMUM and manifest["signing"] == "none"
        release = re.fullmatch(VERSION_PATTERN, manifest["version"])
        assert manifest["game_version"] == (manifest["version"] if release else ""), "incoherent game/package version"
        folder = ROOT / "tmp"
        folder.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="package-ios-", dir=folder) as temporary:
            copy = Path(temporary) / EXECUTABLE
            copy.write_bytes(program)
            inspect_binary(copy, "iOS", IOS_MINIMUM)
        # A system without OpenGL ES, which Apple has long deprecated, starts the game all the same.
        needed = libraries(program)
        assert needed.get("/System/Library/Frameworks/OpenGLES.framework/OpenGLES") is True, "OpenGL ES is not weak"
        room = signing_room(program)
        assert room is None or room >= 16, f"no room for a signature in the program: {room} bytes"

        for language in package_ios.LANGUAGES:
            assert read(f"languages/{language}.txt") == (ROOT / f"languages/{language}.txt").read_bytes(), language
        assert set(manifest["mod_files"]) == {mod.as_posix() for mod in mods}
        for mod in mods:
            data = read(mod.as_posix())
            assert data == (ROOT / mod).read_bytes() and \
                manifest["mod_files"][mod.as_posix()] == hashlib.sha256(data).hexdigest(), f"mod file differs: {mod}"
        assert read("LICENSE.txt") == (ROOT / "LICENSE").read_bytes()
        assert all(read(f"licenses/{license}").strip() for license in package_ios.LICENSES)
    return info, manifest


def check_source(path, archive, info):
    """altstore.json: what AltStore refuses an app for not matching."""
    source = json.loads(path.read_text(encoding="utf-8"))
    assert source["name"] and len(source["apps"]) == 1
    app = source["apps"][0]
    assert app["bundleIdentifier"] == info["CFBundleIdentifier"] and app["category"] == "games"
    assert all(app[key] for key in ("name", "developerName", "localizedDescription", "iconURL"))
    assert app["appPermissions"] == {"entitlements": [], "privacy": {}}
    version = app["versions"][0]
    assert version["version"] == info["CFBundleShortVersionString"] and version["buildVersion"] == info["CFBundleVersion"]
    assert version["downloadURL"].endswith("/" + archive.name) and version["size"] == archive.stat().st_size
    assert re.fullmatch(r"\d{4}-\d{2}-\d{2}", version["date"]) and version["minOSVersion"] == IOS_MINIMUM
    assert all(url.startswith("https://") for url in (app["iconURL"], version["downloadURL"], source["website"]))


def made_up_program(platform=2, minimum=(15, 0), library="/usr/lib/libSystem.B.dylib"):
    """The head of an iPhone's program: what the packager looks at, and nothing that runs."""
    def named(command, name):
        body = name.encode() + b"\0" * (8 - len(name) % 8)
        return struct.pack("<6I", command, 24 + len(body), 24, 2, 0x10000, 0x10000) + body

    commands = [
        struct.pack("<6I", 0x32, 24, platform, minimum[0] << 16 | minimum[1] << 8, 18 << 16, 0),
        struct.pack("<2I", 0x1B, 24) + uuid.UUID("12345678-1234-5678-1234-567812345678").bytes,
        named(LOAD_DYLIB, library),
        named(LOAD_WEAK_DYLIB, "/System/Library/Frameworks/OpenGLES.framework/OpenGLES"),
    ]
    first = 32 + sum(map(len, commands)) + 72 + 2 * 80 + 64   # __text, 64 bytes after this segment's command
    commands.append(struct.pack("<2I16s4Q4I", LOAD_SEGMENT, 72 + 2 * 80, b"__TEXT", 0, first + 16, 0, first + 16, 5, 5, 2, 0)
                    + b"".join(struct.pack("<16s16s2Q8I", name, b"__TEXT", at, 16, at, 2, 0, 0, 0, 0, 0, 0)
                               for name, at in ((b"__text", first), (b"__bss", 0))))
    head = struct.pack("<8I", 0xFEEDFACF, 0x0100000C, 0, 2, len(commands), sum(map(len, commands)), 0x200085, 0)
    return head + b"".join(commands) + b"\0" * (64 + 16)


def test_packager():
    folder = ROOT / "tmp/pc/ios-package-test"
    shutil.rmtree(folder, ignore_errors=True)
    binary, licenses = folder / "build" / EXECUTABLE, folder / "licenses"
    binary.parent.mkdir(parents=True)
    for source in package_ios.LICENSES.values():
        (licenses / source).parent.mkdir(parents=True, exist_ok=True)
        (licenses / source).write_text("a licence\n")

    def built(data, version):
        binary.write_bytes(data)
        (binary.parent / "build-identity.json").write_text(json.dumps(dict(
            revision="0" * 40, version=version, fingerprint="1" * 64, binary_sha256=hashlib.sha256(data).hexdigest())))

    def refused(words, *arguments):
        try:
            package_ios.package(*arguments)
        except ValueError as error:
            assert words in str(error), error
        else:
            raise AssertionError(f"packed what it should refuse: {words}")

    assert signing_room(made_up_program()) == 64
    out, repository = folder / "out", "someone/yfm"
    built(made_up_program(), "v1.2.3")
    archive = package_ios.package(binary, out, "v1.2.3", "ios", licenses, repository)
    info, manifest = check_archive(archive)
    assert archive.name == "yfm-brasil-v1.2.3-ios.ipa" and manifest["game_version"] == "v1.2.3"
    assert (info["CFBundleShortVersionString"], info["CFBundleVersion"]) == ("1.2.3", "1020399")
    check_source(out / package_ios.SOURCE, archive, info)
    refused("rebuild with MEMORIES_VERSION", binary, out, "v1.2.4", "ios", licenses)
    refused("filename-safe", binary, out, "../v1.2.3", "ios", licenses)
    # A development build is packed too, and offered to nobody.
    (out / package_ios.SOURCE).unlink()
    built(made_up_program(), "")
    info, manifest = check_archive(package_ios.package(binary, out, "dev-0123456789ab", "ios", licenses, repository))
    assert info["CFBundleShortVersionString"] == "0.0.0" and not (out / package_ios.SOURCE).exists()
    # Another system's program, one for another iOS, and one that needs a library the app does not have.
    refused("for iOS", binary, out, "dev", "ios-simulator", licenses)
    built(made_up_program(minimum=(26, 0)), "")
    refused("target iOS 15.0", binary, out, "dev", "ios", licenses)
    built(made_up_program(library="@rpath/libother.dylib"), "")
    refused("non-system", binary, out, "dev", "ios", licenses)
    binary.write_bytes(made_up_program())
    refused("build identity", binary, out, "dev", "ios", licenses)
    # The simulator's is a folder.
    built(made_up_program(platform=7), "")
    app = package_ios.package(binary, out, "dev", "ios-simulator", licenses)
    assert plistlib.loads((app / "Info.plist").read_bytes())["CFBundleSupportedPlatforms"] == ["iPhoneSimulator"]
    shutil.rmtree(folder)
    print("package_ios.py: the .ipa's contents, versions, icons and checksum, AltStore's source and 6 refusals passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--archive", type=Path, help="a real .ipa, with its .sha256 beside it")
    args = parser.parse_args()
    if not args.archive:
        test_packager()
        return
    info, manifest = check_archive(args.archive)
    source = args.archive.with_name(package_ios.SOURCE)
    if source.exists():
        check_source(source, args.archive, info)
    print(f"{args.archive.name}: {manifest['version']}, contents, ARM64/minimum iOS, resources and checksum passed"
          + (f"; {source.name} matches it" if source.exists() else ""))


if __name__ == "__main__":
    main()
