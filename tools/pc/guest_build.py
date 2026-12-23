"""Shared guest address tables and Darwin compiler flags for games and mods."""

from pathlib import Path

from build_config import IOS_MINIMUM, MACOS_MINIMUM, ROOT

HOST_LIBC = {
    "printf",
    "sprintf",
    "strcmp",
    "strcpy",
    "bzero",
    "qsort",
    "memcpy",
    "memset",
    "memmove",
    "strlen",
    "strcat",
    "strncmp",
    "strncpy",
    "memcmp",
    "snprintf",
    "vsnprintf",
    "strchr",
    "strrchr",
    "strnlen",
    "strcspn",
    "strspn",
    "strstr",
    "memchr",
    "strtol",
    "strtoul",
    "strtod",
    "atoi",
    "strncat",
    "bsearch",
    "fgets",
    "fread",
    "fwrite",
    "fseek",
    "ftell",
    "fclose",
    "isalnum",
    "isdigit",
    "isspace",
    "tolower",
}
CHECKED_LIBC = {
    "__memcpy_chk",
    "__memmove_chk",
    "__memset_chk",
    "__strcpy_chk",
    "__strncpy_chk",
    "__strcat_chk",
    "__strncat_chk",
    "__sprintf_chk",
    "__snprintf_chk",
    "__vsprintf_chk",
    "__vsnprintf_chk",
    "__strlcpy_chk",
    "__strlcat_chk",
}


def maps():
    result, active = {}, None
    for line in (ROOT / "config/pc/guest_addresses.txt").read_text().splitlines():
        if line.startswith("["):
            active = line[1:-1]
            result[active] = {}
        elif active and len(line.split()) == 2:
            name, address = line.split()
            result[active][name] = int(address, 16)
    return result


ANDROID_API = 24


def apple_system(sdk):
    """The build target an Apple SDK is for, by its folder's name, as xcrun
    gives it: MacOSX15.5.sdk, iPhoneOS18.5.sdk, iPhoneSimulator18.5.sdk."""
    name = Path(sdk).name.lower()
    if name.startswith("iphoneos"):
        return "ios"
    if name.startswith("iphonesimulator"):
        return "ios-simulator"
    return "macos"


def darwin_flags(sdk):
    """Target flags: Darwin with an SDK path (macOS, or the iPhone's system
    where the SDK is its own), Android arm64 when sdk is None
    (build_arm64.py --target android-arm64-translated). -fsigned-char: MIPS and Darwin's char is
    signed, Linux AArch64's is not."""
    if sdk is None:
        # Code mods are ELF objects the game's own loader reads (an app
        # cannot load a library from its data folder, targetSdk 29+):
        # build_mod.py --target aarch64-translated.
        return [f"--target=aarch64-linux-android{ANDROID_API}", "-fPIC", "-fsigned-char"]
    system = apple_system(sdk)
    if system != "macos":
        # The whole triple: the device's code and the simulator's differ in it alone.
        simulator = "-simulator" if system == "ios-simulator" else ""
        return [f"--target=arm64-apple-ios{IOS_MINIMUM}{simulator}", "-isysroot", str(sdk)]
    return ["-isysroot", str(sdk), f"-mmacosx-version-min={MACOS_MINIMUM}"]


def compat_flags(sdk):
    """What is read before a unit's own text: Darwin's extensions, and what
    tells a phone's game from the desktops' (src/pc/compat). The iPhone's
    folder also comes first for <SDL3/SDL_opengl.h>, empty there in SDL."""
    if sdk is None:
        folder = ROOT / "src/pc/compat/android"
        return ["-I" + str(folder), "-include", str(folder / "android_compat.h")]
    if apple_system(sdk) == "macos":
        return ["-D_DARWIN_C_SOURCE"]
    folder = ROOT / "src/pc/compat/ios"
    return ["-D_DARWIN_C_SOURCE", "-I" + str(folder), "-include", str(folder / "ios_compat.h")]


def guest_frontend_flags(sdk):
    """Preserve the PS1 layout until structured guest-memory lowering."""
    return [
        *darwin_flags(sdk),
        "-std=gnu11",
        "-fms-extensions",
        "-O0",
        "-fno-strict-aliasing",
        "-ffp-contract=off",
        "-fwrapv",
        "-fno-stack-protector",
        "-DMEMORIES_PC",
        "-DMEMORIES_TRANSLATED",
        "-D_LANGUAGE_C",
        "-DLANGUAGE_C",
        *compat_flags(sdk),
        "-I" + str(ROOT / "src"),
    ]
