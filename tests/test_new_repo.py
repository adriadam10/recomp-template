"""tools/new_repo.py: the new repository has its own names and nothing that is only the template's."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import new_repo  # noqa: E402


class NewRepo(unittest.TestCase):
    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            cmd = [sys.executable, new_repo.__file__, "my-recomp", "--game", "My Game", "--console", "Wii", "--dir", tmp]
            subprocess.run(cmd, check=True, capture_output=True)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_what_it_has(self):
        files = new_repo.plan()
        self.assertLessEqual({"README.md", "AGENTS.md", ".gitignore", "CHANGELOG.md", "CMakeLists.txt", ".github/workflows/ci.yml"}, set(files))
        self.assertTrue(files["README.md"].match("new/README.md"))
        self.assertFalse([f for f in files if f.startswith("new/") or f == "tools/new_repo.py"])


if __name__ == "__main__":
    unittest.main()
