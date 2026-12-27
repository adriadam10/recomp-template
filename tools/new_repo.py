#!/usr/bin/env python3
"""Make the repository of a new recomp from this one: the same tree with its own name, ready to build and to pass its CI, still with
the example's game until the real one takes its place (the parts marked EXAMPLE).

Usage: python3 tools/new_repo.py NAME --game "Title" --console "Nintendo 3DS" [--dir DIR] [--owner GITHUB_USER] [--apply]
Without --apply it only lists what it would write. It makes a local git repository with recomp-menu as a submodule, and commits and
publishes nothing."""

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OWN = "new/"  # what goes to the new repository in the place of ours: new/README.md is its README.md
OURS = {"README.md", "AGENTS.md", "LICENSE", "tools/new_repo.py", "tests/test_new_repo.py", ".gitmodules", "third_party/recomp-menu"}
MENU = "https://github.com/adriadam10/recomp-menu"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True).stdout


def plan() -> dict[str, Path]:
    """Each file of the new repository and where it comes from."""
    files = git(ROOT, "ls-files", "--cached", "--others", "--exclude-standard").splitlines()
    out = {f: ROOT / f for f in files if f not in OURS and not f.startswith(OWN)}
    return out | {f.removeprefix(OWN).replace("gitignore", ".gitignore"): ROOT / f for f in files if f.startswith(OWN)}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("name", help="like layton-recomp")
    ap.add_argument("--game", required=True)
    ap.add_argument("--console", required=True)
    ap.add_argument("--dir", type=Path, default=Path.home(), help="where its folder goes (the home folder)")
    ap.add_argument("--owner", default="adriadam10")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", a.name):
        ap.error(f"not a name for a package and a program: {a.name}")
    dest = a.dir.resolve() / a.name
    if dest.exists() and any(dest.iterdir()):
        print(f"{dest} already has something in it", file=sys.stderr)
        return 1
    files = plan()
    if not a.apply:
        print(*(dest / f for f in sorted(files)), "nothing written: --apply writes", sep="\n")
        return 0
    words = {"adriadam10/example-recomp": f"{a.owner}/{a.name}", "example-recomp": a.name, "Example Game": a.game, "Example Console": a.console}
    for name, source in files.items():
        to = dest / name
        to.parent.mkdir(parents=True, exist_ok=True)
        data = source.read_bytes()
        if b"\0" not in data:
            text = data.decode()
            for old, new in words.items():
                text = text.replace(old, new)
            data = text.encode()
        to.write_bytes(data)
        to.chmod(source.stat().st_mode)
    git(dest, "init", "-q", "-b", "main")
    git(dest, "config", "core.hooksPath", "tools/git")
    git(dest, "submodule", "add", "-q", MENU, "third_party/recomp-menu")
    git(dest / "third_party/recomp-menu", "checkout", "-q", git(ROOT, "rev-parse", ":third_party/recomp-menu").strip())
    git(dest, "add", "third_party/recomp-menu")
    print(f"{dest}: choose its LICENSE, then the parts marked EXAMPLE")
    return 0


if __name__ == "__main__":
    sys.exit(main())
