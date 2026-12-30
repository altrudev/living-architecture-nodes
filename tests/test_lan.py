import contextlib
import importlib.util
import io
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("lan", REPO / "tools" / "lan.py")
lan = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lan)


class Base(unittest.TestCase):
    def setUp(self):
        self.top = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.top)
        self.use(self.top / "project")

    def use(self, root):
        root.mkdir(parents=True, exist_ok=True)
        self.root = lan.ROOT = root

    def put(self, *names, text="x\n"):
        for name in names:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")

    def run_it(self, name):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = getattr(lan, name + "_project")()
        return code, out.getvalue()


class Conformance(Base):
    def test_every_public_case(self):
        cases = json.loads((REPO / "conformance/scanner/v0.1-cases.json").read_text())["cases"]
        self.assertGreaterEqual(len(cases), 5)
        for case in cases:
            with self.subTest(case["id"]):
                self.use(self.top / case["id"])
                self.put(*case["files"])
                got = lan.scan(self.root, case["source_extensions"])
                self.assertEqual({
                    "missing_required": got["missing_required"],
                    "source_files": [p.as_posix() for p in got["source_files"]],
                    "node_files": [p.as_posix() for p in got["node_files"]],
                    "missing_nodes": [{"source_path": s.as_posix(), "node_path": n.as_posix()} for s, n in got["missing_nodes"]],
                    "orphan_nodes": [p.as_posix() for p in got["orphan_nodes"]],
                }, case["expected"])


class Tool(Base):
    def test_a_project_inside_a_folder_called_build_is_still_checked(self):
        self.use(self.top / "build" / "p")
        self.put("a.js", "ARCH.md", "NERVE.md", "CHANGELOG.node.md")
        code, out = self.run_it("check")
        self.assertEqual(code, 1)
        self.assertIn("missing node file for a.js", out)

    def test_init_check_export_check(self):
        self.put("a.js", "web/index.html", "node_modules/x/i.js")
        self.run_it("init")
        self.assertEqual(self.run_it("check")[0], 0)
        self.run_it("export")
        code, out = self.run_it("check")
        self.assertEqual(code, 0, out)
        self.assertIn("2 source file(s), 2 node file(s)", out)
        self.assertIn("2 node file(s) still have TODO", out)
        self.assertFalse((self.root / "node_modules/x/i.node.md").exists())

    def test_init_overwrites_nothing(self):
        self.put("a.js")
        self.put("a.node.md", "ARCH.md", text="mine")
        self.run_it("init")
        self.assertEqual((self.root / "a.node.md").read_text(), "mine")
        self.assertEqual((self.root / "ARCH.md").read_text(), "mine")

    @unittest.skipIf(os.name == "nt", "links need extra rights on Windows")
    def test_nothing_is_written_through_a_link(self):
        self.put("a.js")
        outside = self.top / "outside.md"
        (self.root / "a.node.md").symlink_to(outside)
        self.run_it("init")
        self.assertFalse(outside.exists())
        (self.root / "diagnostic-export").symlink_to(self.top)
        with self.assertRaises(SystemExit):
            self.run_it("export")

    def test_export_says_what_the_nodes_say_and_null_when_they_say_nothing(self):
        self.put("a.js", "b.js", "c.js")
        self.put("a.node.md", text="- Current health score: 85\n- Current dirty flag: dirty\n\n## Stability state\n\nStable\n")
        self.put("b.node.md", text="nothing here\n")
        self.put("c.node.md", text="- Current health score: 900\n- Current dirty flag:\n")
        self.run_it("export")
        data = json.loads((self.root / "diagnostic-export/living-architecture-nodes-export.json").read_text())
        a, b, c = data["nodes"]
        self.assertEqual((a["source"], a["health_score"], a["dirty_status"], a["stability"]), ("a.js", 85, "dirty", "stable"))
        for node in (b, c):
            self.assertEqual((node["health_score"], node["dirty_status"]), (None, "unknown"))
        self.assertEqual(data["nerve"]["dirty_nodes"], ["a.node.md"])
        item = json.loads((REPO / "schema/diagnostic-export.schema.json").read_text())["properties"]["nodes"]["items"]
        self.assertIn("null", item["properties"]["health_score"]["type"])
        self.assertFalse(set(item["required"]) - set(a))

    def test_a_missing_layer_fails(self):
        self.put("a.js", "ARCH.md", "NERVE.md", "CHANGELOG.node.md")
        self.put("a.node.md", text="# Static layer\n# Dynamic layer\n")
        code, out = self.run_it("check")
        self.assertEqual(code, 1)
        self.assertIn("missing heading: diagnostic layer", out)

    def test_extension_and_action_nodes_pass_too(self):
        self.put("a.js", "ARCH.md", "NERVE.md", "CHANGELOG.node.md")
        self.put("a.node.md", text="## Static layer\n\n## Dynamic layer\n\n## Diagnostic layer\n")
        self.assertEqual(self.run_it("check")[0], 0)

    def test_files_saved_on_windows_are_read(self):
        self.put("a.js", "ARCH.md", "NERVE.md", "CHANGELOG.node.md")
        (self.root / "a.node.md").write_bytes(b"\xef\xbb\xbf# Static layer\r\n# Dynamic layer\r\n# Diagnostic layer\r\n")
        self.assertEqual(self.run_it("check")[0], 0)

    def test_the_example_passes(self):
        lan.ROOT = REPO / "examples" / "small-web-app"
        self.assertEqual(self.run_it("check")[0], 0)


if __name__ == "__main__":
    unittest.main()
