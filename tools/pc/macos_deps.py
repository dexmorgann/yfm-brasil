"""Pinned static dependencies for Apple's ARM64 systems: the Mac's, and the
iPhone's, for the device and for the simulator; no package manager required.
The archives are unpacked once, for all three."""

import hashlib
import json
import os
import platform
import shutil
import subprocess
import tarfile
from pathlib import Path

from build_config import IOS_MINIMUM, MACOS_MINIMUM
from dependency_archives import ARCHIVES
from fetch_tools import download, unpack
from fetch_tools import ensure as ensure_tool

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "tmp/pc/macos-deps"
INSTALL = OUT / "install"
# By build target (build_config.py): xcrun's name for the SDK, the oldest
# system the game runs on, and where the libraries are built and installed.
SYSTEMS = {
    "macos": {"sdk": "macosx", "minimum": MACOS_MINIMUM, "out": OUT},
    "ios": {"sdk": "iphoneos", "minimum": IOS_MINIMUM, "out": ROOT / "tmp/pc/ios-deps/device"},
    "ios-simulator": {"sdk": "iphonesimulator", "minimum": IOS_MINIMUM, "out": ROOT / "tmp/pc/ios-deps/simulator"},
}
# zstd is LLVM's, for the guest pass (llvm_guest.py), which runs on the Mac.
NAMES = ("zstd", "zlib", "libpng", "freetype", "sdl-source")
IOS_NAMES = NAMES[1:]


def install_folder(system="macos"):
    return SYSTEMS[system]["out"] / "install"


def sdk_path(system="macos"):
    sdk = Path(
        subprocess.check_output(
            ["xcrun", "--sdk", SYSTEMS[system]["sdk"], "--show-sdk-path"], text=True
        ).strip()
    )
    if not (sdk / "usr/include/stdlib.h").is_file():
        raise RuntimeError(f"xcrun returned an invalid {SYSTEMS[system]['sdk']} SDK: {sdk}")
    return sdk


def apple_clang(system, name="clang"):
    """Xcode's own compiler for an SDK. It builds what is Objective-C and the
    iPhone's libraries, and links the iPhone's game: LLVM's archive has no
    run-time library of its own for that system (@available asks for it)."""
    return subprocess.check_output(
        ["xcrun", "--sdk", SYSTEMS[system]["sdk"], "--find", name], text=True
    ).strip()


def source(name):
    url, digest = ARCHIVES[name]
    archive = download(url, digest)
    folder = OUT / "src" / name
    stamp = folder / ".archive-sha256"
    if stamp.is_file() and stamp.read_text() == digest:
        return folder
    with tarfile.open(archive) as bundle:
        top = bundle.getnames()[0].split("/")[0]
    temporary = OUT / "src" / (name + ".extract")
    shutil.rmtree(temporary, ignore_errors=True)
    unpack(archive, str(temporary))
    shutil.rmtree(folder, ignore_errors=True)
    (temporary / top).rename(folder)
    shutil.rmtree(temporary)
    stamp.write_text(digest)
    return folder


def ensure(names=None, jobs=8, system="macos"):
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise RuntimeError("The dependency builder for Apple's systems requires an ARM64 Mac")
    phone = system != "macos"
    names = names or (IOS_NAMES if phone else NAMES)
    out, install, minimum = SYSTEMS[system]["out"], install_folder(system), SYSTEMS[system]["minimum"]
    sdk = sdk_path(system)
    if phone:
        compilers = {"clang": apple_clang(system), "clang++": apple_clang(system, "clang++")}
    else:
        from llvm_guest import toolchain

        llvm = toolchain()
        compilers = {"clang": str(llvm / "bin/clang"), "clang++": str(llvm / "bin/clang++")}
    cmake, ninja = ensure_tool("cmake", pinned=True), ensure_tool("ninja", pinned=True)
    options = {
        "zstd": [
            "-DZSTD_BUILD_SHARED=OFF",
            "-DZSTD_BUILD_STATIC=ON",
            "-DZSTD_BUILD_PROGRAMS=OFF",
            "-DZSTD_BUILD_TESTS=OFF",
        ],
        "zlib": [
            "-DZLIB_BUILD_SHARED=OFF",
            "-DZLIB_BUILD_TESTING=OFF",
            "-DBUILD_SHARED_LIBS=OFF",
        ],
        "libpng": [
            "-DPNG_SHARED=OFF",
            "-DPNG_STATIC=ON",
            "-DPNG_TESTS=OFF",
            "-DPNG_TOOLS=OFF",
            "-DPNG_FRAMEWORK=OFF",
            f"-DZLIB_LIBRARY={install}/lib/libz.a",
            f"-DZLIB_INCLUDE_DIR={install}/include",
        ],
        "freetype": [
            "-DBUILD_SHARED_LIBS=OFF",
            "-DFT_DISABLE_ZLIB=ON",
            "-DFT_DISABLE_BZIP2=ON",
            "-DFT_DISABLE_PNG=ON",
            "-DFT_DISABLE_HARFBUZZ=ON",
            "-DFT_DISABLE_BROTLI=ON",
        ],
        "sdl-source": [
            "-DSDL_STATIC=ON",
            "-DSDL_SHARED=OFF",
            "-DSDL_TESTS=OFF",
            "-DSDL_TEST_LIBRARY=OFF",
            "-DSDL_EXAMPLES=OFF",
            "-DSDL_INSTALL=ON",
            # What an iPhone asks the player's leave for (Bluetooth, the camera,
            # the motion sensors) and the game has no use for. Controllers
            # come through the system's own GameController all the same.
            *(["-DSDL_HIDAPI=OFF", "-DSDL_CAMERA=OFF", "-DSDL_SENSOR=OFF"] if phone else []),
        ],
    }
    # CMake takes a build for the machine it runs on unless it is told the system.
    system_options = ["-DCMAKE_SYSTEM_NAME=iOS", "-DCMAKE_SYSTEM_PROCESSOR=arm64"] if phone else []
    libraries = dict(
        zip(
            options, ("libzstd.a", "libz.a", "libpng16.a", "libfreetype.a", "libSDL3.a")
        )
    )

    def tool_identity(path, *version_args):
        executable = Path(path).resolve()
        version = subprocess.check_output(
            [str(executable), *version_args], text=True
        ).splitlines()[0]
        return {"path": str(executable), "version": version}

    compiler_identity = {
        **{name: tool_identity(path, "--version") for name, path in compilers.items()},
        **({} if phone else {"llvm": tool_identity(llvm / "bin/llvm-config", "--version")}),
        "cmake": tool_identity(cmake, "--version"),
        "ninja": tool_identity(ninja, "--version"),
    }
    for name in names:
        directory = source(name)
        if name == "zstd":
            directory /= "build/cmake"
        build = out / "build" / name
        stamp = build / "complete.json"
        command = [
            cmake,
            "-S",
            str(directory),
            "-B",
            str(build),
            "-G",
            "Ninja",
            f"-DCMAKE_MAKE_PROGRAM={ninja}",
            "-DCMAKE_BUILD_TYPE=Release",
            *system_options,
            f"-DCMAKE_C_COMPILER={compilers['clang']}",
            f"-DCMAKE_CXX_COMPILER={compilers['clang++']}",
            *([f"-DCMAKE_OBJC_COMPILER={compilers['clang']}"] if phone else []),
            "-DCMAKE_OSX_ARCHITECTURES=arm64",
            f"-DCMAKE_OSX_DEPLOYMENT_TARGET={minimum}",
            f"-DCMAKE_OSX_SYSROOT={sdk}",
            f"-DCMAKE_INSTALL_PREFIX={install}",
            f"-DCMAKE_PREFIX_PATH={install}",
            f"-DCMAKE_FIND_ROOT_PATH={install};{sdk}",
            "-DCMAKE_FIND_ROOT_PATH_MODE_LIBRARY=ONLY",
            "-DCMAKE_FIND_ROOT_PATH_MODE_INCLUDE=ONLY",
            "-DCMAKE_FIND_ROOT_PATH_MODE_PACKAGE=ONLY",
            "-DCMAKE_FIND_ROOT_PATH_MODE_PROGRAM=NEVER",
            "-DCMAKE_FIND_USE_CMAKE_ENVIRONMENT_PATH=OFF",
            "-DCMAKE_FIND_USE_SYSTEM_ENVIRONMENT_PATH=OFF",
            "-DCMAKE_FIND_USE_PACKAGE_REGISTRY=OFF",
            "-DCMAKE_FIND_USE_SYSTEM_PACKAGE_REGISTRY=OFF",
            f"-DCMAKE_SYSTEM_PREFIX_PATH={install};/usr",
            "-DPKG_CONFIG_EXECUTABLE=/usr/bin/false",
            "-DCMAKE_POLICY_VERSION_MINIMUM=3.5",
            *options[name],
        ]
        fingerprint = json.dumps(
            {
                "command": command,
                "archive": ARCHIVES[name][1],
                "builder": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                "compiler_identity": compiler_identity,
            },
            sort_keys=True,
        )
        if (
            stamp.is_file()
            and stamp.read_text() == fingerprint
            and (install / "lib" / libraries[name]).is_file()
        ):
            continue
        # CMake preserves cached compiler and install-prefix values in its
        # build tree. Reconfigure only from a clean build directory whenever
        # any part of the command, archive, builder, or toolchain changes.
        shutil.rmtree(build, ignore_errors=True)
        environment = {
            key: value
            for key, value in os.environ.items()
            if key
            not in (
                "CPATH",
                "C_INCLUDE_PATH",
                "CPLUS_INCLUDE_PATH",
                "LIBRARY_PATH",
                "CFLAGS",
                "CXXFLAGS",
                "LDFLAGS",
                "SDKROOT",
                "MACOSX_DEPLOYMENT_TARGET",
                "IPHONEOS_DEPLOYMENT_TARGET",
            )
        }
        subprocess.run(command, check=True, env=environment)
        subprocess.run(
            [cmake, "--build", str(build), "--parallel", str(jobs)],
            check=True,
            env=environment,
        )
        subprocess.run([cmake, "--install", str(build)], check=True, env=environment)
        if not (install / "lib" / libraries[name]).is_file():
            raise RuntimeError(f"{name} did not install {libraries[name]}")
        stamp.write_text(fingerprint)
    return install
