#!/usr/bin/env python3
"""The iPhone's package, from build_arm64.py's executable: no disc, and
nothing of anyone's account in it.

    python3 tools/pc/package_ios.py --version v1.2.0           # yfm-brasil-v1.2.0-ios.ipa
    python3 tools/pc/package_ios.py --simulator                # the app's folder, for Xcode's simulator

An .ipa is a zip of Payload/<app>.app. This one is not signed: iOS runs only
what an Apple account signed, and the program the player installs it with
(AltStore, SideStore, iloader...) signs it with theirs, on their computer or
phone (notes/iphone.md). The app has no extension, no framework of its own and
no entitlement, so any account can.

Beside it goes altstore.json, the "source" AltStore and SideStore read to
offer the app and its updates (https://faq.altstore.io/developers/make-a-source),
where the build knows its GitHub repository: a release that carries both files
is found there at .../releases/latest/download/altstore.json.

Nothing here needs a Mac, but the executable does: a build on this machine is
only packed again when it has one. test_package_ios.py checks the result.
"""

import argparse
import datetime
import hashlib
import json
import plistlib
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from build_config import IOS_MINIMUM, ROOT, TARGETS
from package_macos import binary_uuid, inspect_binary, shipped_mod_files, within_root

# As the Android app's (package_android.py): one identity on both phones.
BUNDLE = "org.yfmrecompilado.game"
NAME = "YFM Brasil"
APP = "YFMBrasil.app"
SYSTEMS = {"ios": "iOS", "ios-simulator": "iOS simulator"}
ICONS = ROOT / "src/pc/platform/ios"
LANGUAGES = ("en-eu", "fr", "de", "it", "es", "pt")
LICENSES = {
    "SDL3.txt": "sdl-source/LICENSE.txt",
    "libpng.txt": "libpng/LICENSE",
    "zlib.txt": "zlib/LICENSE",
    "FreeType.txt": "freetype/docs/FTL.TXT",
}
SOURCE = "altstore.json"


def versions(label):
    """(CFBundleShortVersionString, CFBundleVersion) of a package's label: a
    release's own number, and the code that orders the Android app's updates;
    a development build's is 0.0.0, and the count of commits."""
    from build_game32 import VERSION_PATTERN
    from package_android import version_code

    if re.fullmatch(VERSION_PATTERN, label):
        return re.match(r"v(\d+\.\d+\.\d+)", label).group(1), str(version_code(label))
    count = subprocess.check_output(["git", "rev-list", "--count", "HEAD"], cwd=ROOT, text=True).strip()
    return "0.0.0", count


def information(label, target):
    """The app's Info.plist."""
    short, build = versions(label)
    simulator = target == "ios-simulator"
    landscape = ["UIInterfaceOrientationLandscapeLeft", "UIInterfaceOrientationLandscapeRight"]
    return dict(
        CFBundleName=NAME,
        CFBundleDisplayName=NAME,
        CFBundleIdentifier=BUNDLE,
        CFBundleExecutable=TARGETS[target]["executable"],
        CFBundlePackageType="APPL",
        CFBundleInfoDictionaryVersion="6.0",
        CFBundleShortVersionString=short,
        CFBundleVersion=build,
        CFBundleSupportedPlatforms=["iPhoneSimulator" if simulator else "iPhoneOS"],
        # The languages of the system's own screens in the game (the file picker, the share sheet).
        CFBundleDevelopmentRegion="pt-BR",
        CFBundleLocalizations=["pt-BR", "en", "fr", "de", "it", "es"],
        CFBundleIcons=dict(CFBundlePrimaryIcon=dict(CFBundleIconFiles=["AppIcon60x60"])),
        LSRequiresIPhoneOS=True,
        LSApplicationCategoryType="public.app-category.card-games",
        MinimumOSVersion=IOS_MINIMUM,
        UIDeviceFamily=[1],
        UIRequiredDeviceCapabilities=["arm64"],
        # Sideways and over the whole screen, at the display's own resolution (without a launch screen iOS
        # gives an app a smaller one), dark from the first instant, and at 120 Hz where there is one.
        UISupportedInterfaceOrientations=landscape,
        UIRequiresFullScreen=True,
        UILaunchScreen={},
        UIUserInterfaceStyle="Dark",
        UIStatusBarHidden=True,
        CADisableMinimumFrameDurationOnPhone=True,
        # The game's folder in the Files app and on the computer: the disc's image goes in, saves come out (ios.c).
        UIFileSharingEnabled=True,
        LSSupportsOpeningDocumentsInPlace=True,
        # A game, for the system's Game Mode: iOS 18's key and the one since iOS 26.
        GCSupportsGameMode=True,
        LSSupportsGameMode=True,
        GCSupportsControllerUserInteraction=True,
        GCSupportedGameControllers=[dict(ProfileName="ExtendedGamepad")],
    )


def stage_app(app, binary, target, label, identity, licenses):
    """The app's folder."""
    app.mkdir(parents=True)
    data = inspect_binary(binary, SYSTEMS[target], IOS_MINIMUM)
    executable = app / TARGETS[target]["executable"]
    executable.write_bytes(data)
    executable.chmod(0o755)
    (app / "Info.plist").write_bytes(plistlib.dumps(information(label, target)))
    (app / "PkgInfo").write_bytes(b"APPL????")
    for icon in ("AppIcon60x60@2x.png", "AppIcon60x60@3x.png"):
        shutil.copyfile(ICONS / icon, app / icon)
    (app / "languages").mkdir()
    for name in LANGUAGES:
        shutil.copyfile(ROOT / f"languages/{name}.txt", app / f"languages/{name}.txt")
    # The mods that come with the game: their code is in the executable (build_ios_mods.py), the rest is files.
    mods = shipped_mod_files()
    for relative in mods:
        (app / relative).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / relative, app / relative)
    shutil.copyfile(ROOT / "LICENSE", app / "LICENSE.txt")
    (app / "licenses").mkdir()
    for name, source in LICENSES.items():
        shutil.copyfile(licenses / source, app / "licenses" / name)
    manifest = dict(
        version=label,
        game_version=identity["version"],
        revision=identity["revision"],
        build_fingerprint=identity["fingerprint"],
        architecture="arm64",
        system=SYSTEMS[target],
        minimum_ios=IOS_MINIMUM,
        signing="none",
        binary_sha256=hashlib.sha256(data).hexdigest(),
        binary_uuid=binary_uuid(data),
        mod_files={path.as_posix(): hashlib.sha256((app / path).read_bytes()).hexdigest() for path in mods},
    )
    (app / "build.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


def write_ipa(app, archive):
    """Payload/<app>, with its folders as entries of their own, each before what is in it, as Apple's tools do."""
    archive.unlink(missing_ok=True)
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as bundle:
        bundle.mkdir("Payload", 0o755)
        for path in [app, *sorted(app.rglob("*"))]:
            name = "Payload/" + path.relative_to(app.parent).as_posix()
            if path.is_dir():
                bundle.mkdir(name, 0o755)
            else:
                bundle.write(path, name)


def altstore_source(repository, label, archive):
    """What AltStore and SideStore show of the app, and where they download it."""
    short, build = versions(label)
    home, raw = f"https://github.com/{repository}", f"https://raw.githubusercontent.com/{repository}/{label}"
    app = dict(
        name=NAME,
        bundleIdentifier=BUNDLE,
        developerName=repository.split("/")[0],
        subtitle="Yu-Gi-Oh! Forbidden Memories recompilado, em português.",
        localizedDescription=(
            "O jogo do PlayStation recompilado para rodar direto no iPhone, com português, torneio maior, história "
            "ampliada, prêmios equilibrados, dificuldades e mods.\n\nO jogo não vem junto: ele pede a imagem .bin do "
            "seu próprio disco americano (SLUS-01411) na primeira vez que abre."
        ),
        iconURL=f"{raw}/src/pc/platform/ios/store.png",
        tintColor="#E07A46",
        category="games",
        versions=[
            dict(
                version=short,
                buildVersion=build,
                marketingVersion=label.removeprefix("v"),
                date=datetime.date.today().isoformat(),
                localizedDescription=f"O que mudou: {home}/releases/tag/{label}",
                downloadURL=f"{home}/releases/download/{label}/{archive.name}",
                size=archive.stat().st_size,
                minOSVersion=IOS_MINIMUM,
            )
        ],
        # It asks for nothing: no entitlement, and nothing of the player's (test_package_ios.py).
        appPermissions=dict(entitlements=[], privacy={}),
    )
    return dict(
        name=NAME,
        subtitle=app["subtitle"],
        iconURL=app["iconURL"],
        website=home,
        tintColor=app["tintColor"],
        apps=[app],
        news=[],
    )


def package(binary, out, label, target, licenses, repository=""):
    from build_game32 import VERSION_PATTERN

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", label):
        raise ValueError("version must be a filename-safe release label")
    binary, out = within_root(binary), within_root(out)
    identity = json.loads((binary.parent / "build-identity.json").read_text(encoding="utf-8"))
    if identity["binary_sha256"] != hashlib.sha256(binary.read_bytes()).hexdigest():
        raise ValueError("executable differs from its build identity; rebuild before packaging")
    if identity["version"] != (label if re.fullmatch(VERSION_PATTERN, label) else ""):
        raise ValueError("package version differs from executable; rebuild with MEMORIES_VERSION")
    stage = out / "stage"
    if stage.is_symlink():
        raise ValueError("staging directory must not be a symlink")
    # Remove only our previous staging directory, never a caller's output tree.
    shutil.rmtree(stage, ignore_errors=True)
    app = stage / APP
    stage_app(app, binary, target, label, identity, licenses)
    if target == "ios-simulator":
        # The simulator runs only signed code too, but anyone's: the linker's own signature is of the executable alone.
        if sys.platform == "darwin":
            subprocess.run(["codesign", "--force", "--sign", "-", str(app)], check=True)
        print(app)
        return app
    archive = out / f"yfm-brasil-{label}-ios.ipa"
    write_ipa(app, archive)
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    archive.with_name(archive.name + ".sha256").write_text(f"{digest}  {archive.name}\n", encoding="ascii")
    if repository and identity["version"]:
        text = json.dumps(altstore_source(repository, label, archive), indent=2, ensure_ascii=False)
        (out / SOURCE).write_text(text + "\n", encoding="utf-8")
    print(archive)
    return archive


def main():
    from build_game32 import release_repository

    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--simulator", action="store_true", help="the app's folder, for the simulator")
    parser.add_argument("--binary", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--version", help="the release's tag, vX.Y.Z, as the executable was built with (MEMORIES_VERSION)")
    parser.add_argument("--repository", default=release_repository(),
                        help="owner/name of the GitHub repository the release will be in, for altstore.json")
    parser.add_argument("--licenses", type=Path, default=ROOT / "tmp/pc/macos-deps/src",
                        help="the folder of the libraries' sources (macos_deps.py)")
    args = parser.parse_args()
    target = "ios-simulator" if args.simulator else "ios"
    label = args.version or "dev-" + subprocess.check_output(
        ["git", "rev-parse", "--short=12", "HEAD"], cwd=ROOT, text=True
    ).strip()
    package(
        args.binary or ROOT / TARGETS[target]["build"] / TARGETS[target]["executable"],
        args.out or ROOT / "tmp/pc-release" / target,
        label,
        target,
        args.licenses,
        args.repository,
    )


if __name__ == "__main__":
    main()
