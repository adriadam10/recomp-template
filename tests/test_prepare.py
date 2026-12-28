"""tools/prepare.py: a copy that is not the game is refused in words, before anything is written (the launcher shows them to the player), and
the right one is set up once."""

import lzma
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
GOOD = (ROOT / "tests/example.example").read_bytes()


class Prepare(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name)
        self.data = self.folder / "data"

    def prepare(self, content: bytes | None, *args: str) -> tuple[int, str]:
        cmd = [sys.executable, ROOT / "tools/prepare.py", "--data", self.data, *args]
        if content is not None:
            (self.folder / "copy.example").write_bytes(content)
            cmd.append(f"--game={self.folder / 'copy.example'}")
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout

    def test_another_file(self):
        code, out = self.prepare(b"hello")
        self.assertEqual((code, out.split()[:2]), (1, ["wrong-input", "game"]))
        self.assertFalse((self.data / "ready").exists())

    def test_no_copy(self):
        code, out = self.prepare(None)
        self.assertEqual((code, out.split()[:2]), (1, ["wrong-input", "game"]))

    def test_the_game(self):
        code, out = self.prepare(GOOD)
        self.assertEqual(code, 0, out)
        self.assertTrue((self.data / "ready").exists())
        self.assertNotIn("Compiling", self.prepare(None)[1])  # (nothing changed)
        self.assertIn("Compiling", self.prepare(None, "--again")[1])
        self.assertIn("Compiling", self.prepare(GOOD + b"player ff0000 8 1\n")[1])

    def test_unreadable_profile(self):
        """A profile the compiler cannot read (gcc, a clang older than the package's, a damaged file) must not stop the set-up."""
        for name in ("tools", "runtime"):
            shutil.copytree(ROOT / name, self.folder / "repo" / name, ignore=shutil.ignore_patterns("__pycache__"))
        script, trained = self.folder / "repo/tools/prepare.py", self.folder / "repo/tools/game.profdata.xz"
        for content in (b"not even xz", lzma.compress(b"not a profile")):
            trained.write_bytes(content)
            cmd = [sys.executable, script, "--data", self.data, f"--game={ROOT / 'tests/example.example'}"]
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
            self.assertEqual(r.returncode, 0, r.stdout)
            self.assertIn("Compiling", r.stdout)  # (another profile: the code is made again)
            self.assertIn("profile: not used", (self.data / "logs/setup.log").read_text())

    def test_damaged(self):
        code, out = self.prepare(GOOD + b"nonsense\n")
        self.assertEqual(code, 1)
        self.assertIn("nonsense", out)
        self.assertFalse((self.data / "ready").exists())


if __name__ == "__main__":
    unittest.main()
