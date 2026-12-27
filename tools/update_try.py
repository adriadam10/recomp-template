#!/usr/bin/env python3
"""Try the program's own update from end to end, hidden: an older package takes a newer one from a server of our own, starts it, and that
one sets the game up again and plays, with the save as it was. Why: the update can otherwise be tried only once a release is out, and a
broken one leaves its players without the next.

Usage: python3 tools/update_try.py OLD NEW DATA FOLDER    exit code 0 if all went well
OLD, NEW: two AppImages, two .tar.xz or two .zip of tools/package.py. DATA: a folder set up by any version, copied. FOLDER: for the try,
it must not exist. The program takes the offer by itself with RECOMP_UPDATE=1 (runtime/update.cpp)."""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

APP = "example-recomp"
WINDOWS = os.name == "nt"


def serve(package: Path) -> ThreadingHTTPServer:
    """GitHub's answer for the latest release, with one package in it, and the package."""
    data, version = package.read_bytes(), re.search(r"-(\d+\.\d+\.\d+)-", package.name)[1]

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            url = f"http://{self.headers['Host']}/{package.name}"
            asset = {"name": package.name, "size": len(data), "digest": f"sha256:{hashlib.sha256(data).hexdigest()}"}
            body = json.dumps({"tag_name": f"v{version}", "assets": [{**asset, "browser_download_url": url}]}).encode()
            if self.path == f"/{package.name}":
                body = data
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *_) -> None:
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def install(package: Path, folder: Path) -> Path:
    """The package as a player has it; its program."""
    if package.suffix == ".AppImage":
        program = Path(shutil.copy2(package, folder / f"{APP}.AppImage"))
        program.chmod(0o755)
        return program
    shutil.unpack_archive(package, folder / "unpacked", **({} if package.suffix == ".zip" else {"filter": "tar"}))
    (top,) = (folder / "unpacked").iterdir()
    top.rename(folder / "app")
    (folder / "app/mine.txt").write_text("the player's")
    return folder / "app" / (f"{APP}.exe" if WINDOWS else APP)


def text(path: Path) -> str:
    try:
        return path.read_text(errors="replace")
    except OSError:  # not there yet, or being written
        return ""


def main() -> int:
    if len(sys.argv) != 5:
        sys.exit(__doc__)
    old, new, data, folder = (Path(a).absolute() for a in sys.argv[1:])
    if folder.exists():
        sys.exit(f"{folder} is there already")
    folder.mkdir(parents=True)
    shutil.copytree(data, folder / "data")
    save = folder / "data/user/kept"  # (not the game's: only to see that the folder is left alone)
    save.parent.mkdir(exist_ok=True)
    save.write_text("kept")
    program, want = install(old, folder), re.search(r"-(\d+\.\d+\.\d+)-", new.name)[1]
    ready, log, orders = folder / "data/ready", folder / f"data/logs/{APP}.log", folder / "orders"
    log.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("RECOMP", "APPIMAGE", "APPDIR"))}
    env |= {"SDL_VIDEO_DRIVER": "dummy", "SDL_RENDER_DRIVER": "software", "SDL_AUDIO_DRIVER": "dummy", "RECOMP_UPDATE": "1"}
    env |= {"RECOMP_UPDATE_API": f"http://127.0.0.1:{serve(new).server_port}", "RECOMP_LIVE": str(orders)}
    start = time.monotonic()
    subprocess.Popen([program, "--data", folder / "data"], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    plays = False
    while not plays and time.monotonic() - start < 240:
        time.sleep(0.5)
        plays = ready.exists() and text(ready).strip() == want and "game: running" in text(log) and "update: latest" in text(log)
    orders.write_text("RIGHT 10\nQUIT\n")  # (the old one would have read it too: it is given to the new one only)
    until = time.monotonic() + 20
    saved = folder / "data/user/save.bin"
    while not saved.exists() and time.monotonic() < until:
        time.sleep(0.2)
    checks = {
        "the new version set the game up and plays": plays,
        "it takes orders, ends and saves": saved.exists(),
        "the save is there": save.exists(),
        "and a copy of it": (folder / f"data/backups/before {want}/kept").exists(),
        "no download is left": not (folder / f".{APP}-update").exists() and not (folder / "app/update").exists(),
    }
    if (folder / "app").exists():
        checks["a file of the player's is left alone"] = (folder / "app/mine.txt").exists()
    for what, ok in checks.items():
        print("ok " if ok else "NO ", what)
    print(f"{time.monotonic() - start:.0f} s")
    if not all(checks.values()):
        print(text(log.with_name(log.name + ".prev")), text(log), sep="\n---- the last start\n")
    return 0 if all(checks.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
