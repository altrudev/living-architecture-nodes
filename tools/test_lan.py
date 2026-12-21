"""Run: python3 tools/test_lan.py  (stdlib only). DDC audit 2026-12-21: the reference tool never writes through symbolic links."""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).with_name("lan.py")


def run(cwd, *args):
    return subprocess.run([sys.executable, str(TOOL), *args], cwd=cwd, capture_output=True, text=True)


class ReferenceToolTest(unittest.TestCase):
    def test_init_creates_required_files_and_nodes(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d, "a.py").write_text("a = 1\n")
            run(d, "init")
            for name in ("ARCH.md", "NERVE.md", "CHANGELOG.node.md", "a.node.md"):
                self.assertTrue(Path(d, name).is_file(), name)
            self.assertEqual(run(d, "check").returncode, 0)

    def test_never_writes_through_symbolic_links(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as outside:
            Path(d, "a.py").write_text("a = 1\n")
            Path(outside, "v.py").write_text("v = 1\n")
            os.symlink(outside, Path(d, "lib"))
            os.symlink(Path(outside, "arch.md"), Path(d, "ARCH.md"))
            os.symlink(Path(outside, "node.md"), Path(d, "a.node.md"))
            os.symlink(outside, Path(d, "diagnostic-export"))
            run(d, "init")
            run(d, "export")
            self.assertEqual(sorted(os.listdir(outside)), ["v.py"])
            self.assertIn("symbolic link", run(d, "check").stdout)


if __name__ == "__main__":
    unittest.main()
