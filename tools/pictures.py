#!/usr/bin/env python3
"""Play the scenes of tests/pictures and compare what they show with the pictures there: each NAME.orders (runtime/live.h) is played
hidden, from the start and with no save, and each `FRAME x.png` in it is compared with tests/pictures/x.png.

Why: a change of the runtime that breaks the picture is seen before a player sees it. EXAMPLE: these pictures are of a game of ours;
those of a real game are not put in git, so FOLDER is then one outside it.

Usage: python3 tools/pictures.py PROGRAM DATA [--folder FOLDER] [--update]    DATA: a folder set up by tools/prepare.py (not changed)
Exit code 1 if a picture has more than 0.1 % of its values different (another processor rounds differently), 2 if a scene fails."""

import argparse
import os
import shutil
import struct
import subprocess
import sys
import tempfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LIMIT = 0.1  # %


def pixels(path: Path) -> tuple[int, int, bytes]:
    """A PNG of 8 bits RGBA, as the program writes them: width, height and its values."""
    data, at, packed = path.read_bytes(), 8, b""
    width, height, depth, kind = struct.unpack(">IIBB", data[16:26])
    if (depth, kind) != (8, 6):
        raise ValueError(f"{path}: not RGBA of 8 bits")
    while at < len(data):
        size, name = struct.unpack(">I4s", data[at : at + 8])
        if name == b"IDAT":
            packed += data[at + 8 : at + 8 + size]
        at += 12 + size
    raw, stride = zlib.decompress(packed), width * 4
    out, above = bytearray(), bytearray(stride)
    for y in range(height):
        how, line = raw[y * (stride + 1)], bytearray(raw[y * (stride + 1) + 1 : (y + 1) * (stride + 1)])
        for i in range(stride):
            a, b, c = (line[i - 4], above[i], above[i - 4]) if i >= 4 else (0, above[i], 0)
            if how == 4:
                p = a + b - c
                add = min((abs(p - a), 0, a), (abs(p - b), 1, b), (abs(p - c), 2, c))[2]
            else:
                add = (0, a, b, (a + b) // 2)[how]
            line[i] = (line[i] + add) & 255
        out += line
        above = line
    return width, height, bytes(out)


def play(program: Path, data: Path, scene: Path, out: Path) -> str:
    """The scene's pictures, in OUT; "" or what went wrong."""
    mine = out / "data"
    shutil.copytree(data, mine, ignore=shutil.ignore_patterns("user", "logs", "cache", "backups"))
    orders = "".join(f"FRAME {out / s[6:]}\n" if s.startswith("FRAME ") else f"{s}\n" for s in scene.read_text().splitlines())
    (out / "orders").write_text(orders + "QUIT\n", newline="\n")
    env = {**os.environ, "SDL_VIDEO_DRIVER": "dummy", "SDL_RENDER_DRIVER": "software", "SDL_AUDIO_DRIVER": "dummy"}
    env |= {"RECOMP_LIVE": str(out / "orders"), "RECOMPLAUNCHER": "1"}  # (it does not look for a newer version)
    env.pop("RECOMPLAUNCHER_DATA", None)
    try:
        r = subprocess.run([program, "--play", "--data", mine], env=env, capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return "it did not end in 120 s"
    return "" if r.returncode == 0 else f"exit code {r.returncode}\n{r.stderr[-2000:]}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("program", type=Path)
    ap.add_argument("data", type=Path)
    ap.add_argument("--folder", type=Path, default=Path(__file__).resolve().parents[1] / "tests/pictures")
    ap.add_argument("--update", action="store_true", help="these are the good ones from now on: look at them")
    args = ap.parse_args()
    scenes = sorted(args.folder.glob("*.orders"))
    code = 0 if scenes else 2
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(4) as pool:
        outs = [Path(tmp) / scene.stem for scene in scenes]
        for out in outs:
            out.mkdir()
        results = pool.map(lambda pair: play(args.program.resolve(), args.data.resolve(), *pair), zip(scenes, outs, strict=True))
        for scene, out, wrong in zip(scenes, outs, results, strict=True):
            names = [s[6:] for s in scene.read_text().splitlines() if s.startswith("FRAME ")]
            missing = [n for n in names if not (out / n).exists()]
            if wrong or missing:
                print(f"{scene.stem}: {wrong or 'no picture ' + ', '.join(missing)}")
                code = 2
                continue
            for name in names:
                if args.update:
                    shutil.copyfile(out / name, args.folder / name)
                    print(f"{name}: written")
                    continue
                was, now = pixels(args.folder / name), pixels(out / name)
                different = 100 * sum(a != b for a, b in zip(was[2], now[2], strict=False)) / len(was[2]) if was[:2] == now[:2] else 100
                print(f"{name}: {'ok' if different <= LIMIT else 'DIFFERENT'}, {different:.3f} %")
                if different > LIMIT:
                    code = code or 1
                    if keep := os.environ.get("PICTURES_OUT"):
                        shutil.copyfile(out / name, Path(keep) / name)
    return code


if __name__ == "__main__":
    sys.exit(main())
