#!/usr/bin/env python3
"""Train the game's profile: which functions and branches run, so that each player's set-up compiles the game for them.

Why: translated code is large and mostly never runs, and what runs is spread over all of it: the processor waits for its instruction
cache. In mkw-recomp a race runs 45 000 of 236 688 functions, and compiling with a profile took 7 % off the game's threads. The
profile holds names and counts, nothing of the game's code, so it goes in git and in the package (tools/game.profdata.xz), and
tools/prepare.py uses it on Linux and Windows alike. Without that file, everything is as before.

It instruments the game with the zig of the package (tools/package.py), plays the scenes of tests/pictures and merges their counts
with LLVM's own tools, which zig does not bring: fetched by sha256 from conda-forge into build/downloads. They have to be of zig's LLVM: a
newer one writes a profile that the player's zig cannot read. EXAMPLE: a real recomp trains on the scenes where the time goes.

After a change of the translator, a function whose code is another loses its counts and nothing else: train it again now and then.
Two things for a real recomp: a loop that waits for another thread needs its compiler barrier also around calls, which a
profile lets clang put inside the loop; and objects kept between set-ups take the profile's content in their key, not its path.

Usage: python3 tools/pgo.py PROGRAM COPY [--folder FOLDER]    on Linux, with Python 3.14 or newer
       PROGRAM: the one CMake builds; COPY: the game; FOLDER: the scenes (tests/pictures)"""

import argparse
import lzma
import os
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

import package
import pictures
import prepare
import translate

LLVM = "https://conda.anaconda.org/conda-forge/linux-64/"
PINS = {
    "llvm-tools": (
        LLVM + "llvm-tools-22-22.1.8-hff5219a_4.conda",
        "c5d1145a6940bb0de919b39beb2efded3f09663928bdcc20b6a503656390946b",
    ),
    "libllvm": (
        LLVM + "libllvm22-22.1.8-h1f54d52_4.conda",
        "766cd4b73adb9370c086a084bc11e6d0f52a5aa05df489d6f93810e24f0470d9",
    ),
    "compiler-rt": (
        LLVM + "compiler-rt22_linux-64-22.1.8-h0e38de2_2.conda",
        "904e27f8b3b546bea397e2c68d5c82c6f0a24dbe24def9a7dee714e0b679c586",
    ),
}


# The counts written as the game's library goes. LLVM's own way, a function that runs as the program exits, would be left pointing to a
# library that is not there: the program unloads it before (a crash on Linux), so __llvm_profile_runtime, which asks for it, stays out.
WRITER = """void __llvm_profile_initialize_file(void);
int __llvm_profile_write_file(void);
__attribute__((destructor)) static void counts(void) { __llvm_profile_initialize_file(); __llvm_profile_write_file(); }
"""


def tool(name: str, downloads: Path) -> Path:
    """A conda-forge package's files, unpacked once."""
    to = downloads / PINS[name][0].rsplit("/", 1)[1].removesuffix(".conda")
    if not to.exists():
        with tempfile.TemporaryDirectory(dir=downloads) as tmp:
            with zipfile.ZipFile(package.fetch(name, downloads)) as z:
                inner = next(n for n in z.namelist() if n.startswith("pkg-"))
                z.extract(inner, tmp)
            with tarfile.open(Path(tmp) / inner) as t:
                t.extractall(Path(tmp) / "out", filter="tar")
            (Path(tmp) / "out").rename(to)
    return to


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("program", type=Path)
    ap.add_argument("copy", type=Path)
    ap.add_argument("--folder", type=Path, default=package.ROOT / "tests/pictures")
    args = ap.parse_args()
    downloads = package.ROOT / "build/downloads"
    downloads.mkdir(parents=True, exist_ok=True)
    package.PINS.update(PINS)
    if not (zig := downloads / "zig").exists():
        package.unpack(package.fetch("zig", downloads), zig)
    counts = next(tool("compiler-rt", downloads).rglob("libclang_rt.profile-x86_64.a"))
    merge, lib = tool("llvm-tools", downloads) / "bin/llvm-profdata-22", tool("libllvm", downloads) / "lib"
    with tempfile.TemporaryDirectory() as tmp:
        work, data = Path(tmp), Path(tmp) / "data"
        # set up as a player's, so that the scenes find everything, and then the game's code changed for one that counts
        subprocess.run(["python3", package.ROOT / "tools/prepare.py", f"--game={args.copy.resolve()}", "--data", data], check=True)
        (work / "code.c").write_text(translate.translate(args.copy.read_text()))
        cc = [zig / "zig", "cc", "-target", prepare.TARGET]
        env = {**os.environ, "ZIG_GLOBAL_CACHE_DIR": f"{work}/zig", "ZIG_LOCAL_CACHE_DIR": f"{work}/zig"}
        make = ["-fprofile-instr-generate", "-I", package.ROOT / "runtime", "-c", work / "code.c", "-o", work / "code.o"]
        subprocess.run([*cc, *prepare.FLAGS, *make], env=env, check=True)
        (work / "writer.c").write_text(WRITER)
        link = ["-shared", work / "code.o", work / "writer.c", counts, "-o", data / prepare.MODULE]
        subprocess.run([*cc, *link], env=env, check=True)
        os.environ["LLVM_PROFILE_FILE"] = f"{work}/%p.profraw"
        for scene in sorted(args.folder.glob("*.orders")):
            (out := work / scene.stem).mkdir()
            if wrong := pictures.play(args.program.resolve(), data, scene, out):
                raise SystemExit(f"{scene.stem}: {wrong}")
        raws = sorted(work.glob("*.profraw"))
        if not raws:
            raise SystemExit("no counts were written: was the game unloaded?")
        env = {**os.environ, "LD_LIBRARY_PATH": str(lib)}
        subprocess.run([merge, "merge", "--sparse", "-o", work / "game.profdata", *raws], env=env, check=True)
        subprocess.run([merge, "show", "--topn=5", work / "game.profdata"], env=env, check=True)
        prepare.PROFILE.write_bytes(lzma.compress((work / "game.profdata").read_bytes(), preset=9))
    print(f"{prepare.PROFILE.relative_to(package.ROOT)}: {prepare.PROFILE.stat().st_size} bytes")


if __name__ == "__main__":
    main()
