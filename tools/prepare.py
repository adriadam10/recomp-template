#!/usr/bin/env python3
"""Set the game up on the player's PC from their own copy: keep what the game reads, translate its code to C and compile it into
game.so (game.dll on Windows). Nothing of the game is in the package, so this runs once before playing, and again after an
update that changes how the code is made.

Why a script and not steps in a README: recomp-menu and RecompLauncher run it ("prepare" in recomplauncher.json) and read its
lines: `progress <0-1> <text>`, and `wrong-input game <why>` for a copy that is not the right one. The package carries the
Python that runs it and zig as the C compiler (tools/package.py), so the player installs nothing.

Usage: example-recomp --prepare [--game=FILE] [--data DIR] [--again]
       python3 tools/prepare.py ...      from a source tree, with the system's clang or gcc
Without --game, the copy kept in DIR/game by an earlier run is used. It leaves game/, game.so, build.json, ready (written last,
with the version that made it) and logs/setup.log."""

import argparse
import contextlib
import hashlib
import json
import lzma
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import translate

ROOT = Path(__file__).resolve().parents[1]  # the repository, or setup/src in a package
APP = "example-recomp"
NEEDED = "It has to be Example Game (.example)."
WINDOWS = os.name == "nt"
MODULE = "game.dll" if WINDOWS else "game.so"
FLAGS = ["-O2", "-w", "-ffp-contract=off", "-fno-strict-aliasing", "-std=gnu11", *([] if WINDOWS else ["-fPIC"])]
TARGET = "x86_64-windows-gnu" if WINDOWS else "x86_64-linux-gnu.2.31"  # (no newer glibc than the program asks for)
PROFILE = ROOT / "tools/game.profdata.xz"  # how often each function of the game ran (tools/pgo.py), if it was trained
HIDDEN = {"creationflags": subprocess.CREATE_NO_WINDOW} if WINDOWS else {}  # no console window for each step


class Failed(Exception):
    """A step that did not work, said in words for the player."""


class WrongInput(Failed):
    pass


def say(done: float, text: str) -> None:
    print(f"progress {done:.3f} {text}", flush=True)


def data_dir() -> Path:  # (runtime/app.cpp has the same rule)
    if d := os.environ.get("RECOMPLAUNCHER_DATA"):
        return Path(d)
    if WINDOWS:
        return Path(os.environ.get("LOCALAPPDATA") or ".") / APP
    return Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / APP


def check(copy: Path) -> None:
    """EXAMPLE: a real recomp looks at the copy's header, its region and whether it is encrypted, and says which."""
    try:
        with open(copy, "rb") as f:
            start = f.read(len(translate.MAGIC))
    except OSError as e:
        raise WrongInput("The file cannot be read.") from e
    if start != translate.MAGIC.encode():
        raise WrongInput(f"This is another file. {NEEDED}")


def sources_id() -> str:
    """What the code depends on besides the copy: a version with the same sources need not make it again."""
    h = hashlib.sha256(" ".join(FLAGS).encode())
    for name in ("tools/prepare.py", "tools/translate.py", "runtime/machine.h"):
        h.update(name.encode() + b"\0" + (ROOT / name).read_bytes().replace(b"\r\n", b"\n"))
    if PROFILE.exists():
        h.update(PROFILE.read_bytes())
    return h.hexdigest()


def compiler() -> list[str]:
    zig = ROOT.parent / "zig" / ("zig.exe" if WINDOWS else "zig")
    if zig.exists():
        return [str(zig), "cc", "-target", TARGET]
    found = os.environ.get("CC") or shutil.which("clang") or shutil.which("gcc")
    if not found:
        raise Failed("There is no C compiler: install clang or gcc.")
    return [found]


def put(new: Path, out: Path) -> None:
    """NEW as OUT, also while a program that is still open uses the old one: Windows does not replace a library in use, but lets it be
    renamed. After an update asked for from the game, that is the version before."""
    for old in out.parent.glob(f"{out.name}.old*"):
        with contextlib.suppress(OSError):  # (still in use)
            old.unlink()
    try:
        new.replace(out)
    except PermissionError:
        out.rename(out.with_name(f"{out.name}.old{os.getpid()}"))
        new.replace(out)


def with_profile(cc: list[str], folder: Path, env: dict, log) -> tuple[list[str], list[str]]:
    """The flags that compile and link the game with its trained profile: the paths that run are laid out straight and kept together.
    Tried first on an empty file: gcc and a clang older than the profile's cannot read it, and the game is then made without."""
    if not PROFILE.exists():
        return [], []
    try:
        (folder / "game.profdata").write_bytes(lzma.decompress(PROFILE.read_bytes()))
        why = ""
    except (OSError, lzma.LZMAError) as e:
        why = str(e)
    use, empty = [f"-fprofile-instr-use={folder / 'game.profdata'}"], folder / "empty.h"
    if not why:
        empty.write_text("")
        cmd = [*cc, *use, "-x", "c", "-c", str(empty), "-o", str(folder / "empty.out")]
        why = subprocess.run(cmd, capture_output=True, text=True, env=env, **HIDDEN).stderr.strip()
    print(f"profile: not used: {why[-300:]}" if why else "profile: used", file=log)
    if why:
        return [], []
    if WINDOWS:  # (there clang names what runs only when each function has its section, and the linker sorts them by name)
        return [*use, "-ffunction-sections"], []
    (folder / "hot.ld").write_text("SECTIONS { .text.hot : { *(.text.hot .text.hot.*) } } INSERT BEFORE .text;\n")
    return use, [f"-Wl,-T,{folder / 'hot.ld'}"]  # (zig refuses -z keep-text-section-prefix, which would do the same)


def compile_code(folder: Path, out: Path, log) -> None:
    cc = compiler()
    env = {**os.environ, "ZIG_GLOBAL_CACHE_DIR": str(folder / "zig"), "ZIG_LOCAL_CACHE_DIR": str(folder / "zig")}
    use, link = with_profile(cc, folder, env, log)
    files = sorted(folder.glob("*.c"), key=lambda p: -p.stat().st_size)  # the largest first, so none is left for the end
    total, done = sum(p.stat().st_size for p in files), 0

    def run(*args) -> subprocess.CompletedProcess:
        return subprocess.run([*cc, *map(str, args)], capture_output=True, text=True, env=env, **HIDDEN)

    def one(src: Path) -> tuple[Path, subprocess.CompletedProcess]:
        return src, run(*FLAGS, *use, "-I", ROOT / "runtime", "-c", src, "-o", src.with_suffix(".o"))

    with ThreadPoolExecutor(os.cpu_count() or 1) as pool:  # (a big game: as many as fit in the free memory, see layton-recomp)
        for f in as_completed([pool.submit(one, p) for p in files]):
            src, r = f.result()
            if r.returncode:
                pool.shutdown(cancel_futures=True)
                log.write(r.stderr)
                raise Failed(f"{src.name} did not compile: {r.stderr.strip()[-600:]}")
            done += src.stat().st_size
            say(0.3 + 0.6 * done / total, "Compiling the game's code")
    part = folder / out.name  # (on Windows a .lib is left next to it)
    r = run("-shared", *link, *(p.with_suffix(".o") for p in files), "-o", part)
    log.write(r.stderr)
    if r.returncode:
        raise Failed(f"The game's code was not linked: {r.stderr.strip()[-600:]}")
    put(part, out)


def build(args: argparse.Namespace, log) -> None:
    data, kept, made = args.data, args.data / "game/copy.example", args.data / "build.json"
    if args.game:
        check(args.game)
    elif not kept.exists():
        raise WrongInput(f"Choose your copy of the game. {NEEDED}")
    version_file = ROOT.parent / "VERSION"  # the package's
    version = version_file.read_text().strip() if version_file.exists() else ""
    want = {"sources": sources_id(), "copy": hashlib.sha256((args.game or kept).read_bytes()).hexdigest()}
    old = json.loads(made.read_text()) if made.exists() else {}
    if not args.again and old == want and (data / MODULE).exists() and kept.exists():
        (data / "ready").write_text(version)
        return say(1, "Ready to play")
    (data / "ready").unlink(missing_ok=True)
    if args.game:
        say(0, "Copying the game's files")
        kept.parent.mkdir(parents=True, exist_ok=True)
        if args.game.resolve() != kept.resolve():
            shutil.copyfile(args.game, kept)
    work = data / "cache/build"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    say(0.1, "Translating the game's code")
    (work / "code.c").write_text(translate.translate(kept.read_text()))
    say(0.3, "Compiling the game's code")
    compile_code(work, data / MODULE, log)
    shutil.rmtree(work, ignore_errors=True)  # (an antivirus may still be reading a file there)
    made.write_text(json.dumps(want))
    (data / "ready").write_text(version)
    say(1, "Ready to play")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--game", type=Path)
    ap.add_argument("--data", type=Path, default=data_dir())
    ap.add_argument("--again", action="store_true", help="even if nothing seems to need it")
    args = ap.parse_args()
    args.data = args.data.absolute()
    (args.data / "logs").mkdir(parents=True, exist_ok=True)
    with open(args.data / "logs/setup.log", "w", encoding="utf-8", errors="replace") as log:
        try:
            build(args, log)
        except WrongInput as e:
            print(f"wrong-input game {e}", flush=True)
            return 1
        except (Failed, OSError, ValueError) as e:
            print(e, file=log)
            print(f"The game could not be set up. {e}\nWhole log: {args.data / 'logs/setup.log'}", flush=True)
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
