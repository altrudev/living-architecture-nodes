#!/usr/bin/env python3
"""
Living Architecture Nodes starter CLI.

Commands:
  python tools/lan.py init
  python tools/lan.py check
  python tools/lan.py export

This starter tool is intentionally local-first and does not transmit data.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import re
from pathlib import Path
from typing import Dict, Iterable, List


ROOT = Path.cwd()


NODE_TEMPLATE = """# {name}.node.md

## Node identity

- Node name: {name}
- Source file/folder: {source}
- Node owner:
- Created: {date}
- Last updated: {date}
- Current health score: 80
- Current dirty flag: clean

---

# Static layer

## Purpose

TODO

## Responsibility boundary

Responsible for:

- TODO

Not responsible for:

- TODO

## Dependencies

| Dependency | Type | Reason | Risk |
|---|---|---|---|
|  |  |  |  |

## Dependents

| Dependent | Relationship | Risk if this changes |
|---|---|---|
|  |  |  |

## Contracts

### Inputs

- TODO

### Outputs

- TODO

### Side effects

- TODO

### Error behavior

- TODO

---

# Dynamic layer

## Stability state

Under active change

## Recent mutations

| Date | Change | Reason | Affected dependents |
|---|---|---|---|
| {date} | Initial node created | LAN init | unknown |

## Known fragile points

- TODO

## Interaction warnings

- TODO

## Performance observations

- TODO

## Security notes

- TODO

---

# Diagnostic layer

Append-only. Do not overwrite past entries.

## Past bug patterns

| Date | Bug pattern | Root cause | Resolution | Regression test/check |
|---|---|---|---|---|
|  |  |  |  |  |

## Near misses

| Date | Near miss | Why it almost broke | Preventive action |
|---|---|---|---|
|  |  |  |  |

## Regression triggers

- TODO

## Suspected hidden coupling

| Date | Coupled module/behavior | Evidence | Confidence |
|---|---|---|---|
|  |  |  | observed / likely / inferred |
"""


REQUIRED = ["ARCH.md", "NERVE.md", "CHANGELOG.node.md"]
EXPORT_DIR = "diagnostic-export"
# The same defaults as the GitHub Action and the VS Code extension, so all three agree about one project.
IGNORED_DIRS = {
    ".git", "node_modules", "dist", "build", "out", "coverage", ".next", ".nuxt", ".turbo", ".cache", "vendor",
    ".venv", "venv", "__pycache__", ".lan-action", ".lan-vscode", EXPORT_DIR,
}
SOURCE_EXTENSIONS = {
    ".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".py", ".cs", ".java", ".go", ".rs", ".php", ".rb", ".swift",
    ".kt", ".kts", ".vue", ".svelte", ".html", ".css", ".yml", ".yaml",
}


def now_date() -> str:
    return _dt.datetime.now().date().isoformat()


def project_files(root: Path) -> List[Path]:
    """Every file, relative to the project. Folder names above the project don't count, and links are not followed."""
    found = []
    for folder, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in IGNORED_DIRS)
        found += [(Path(folder) / f).relative_to(root) for f in sorted(files) if not (Path(folder) / f).is_symlink()]
    return found


def node_path_for(source: Path) -> Path:
    return source.with_name(f"{source.stem}.node.md")


def scan(root: Path, extensions: Iterable[str] = SOURCE_EXTENSIONS) -> Dict[str, list]:
    files = project_files(root)
    nodes = [f for f in files if f.name.lower().endswith(".node.md") and f.as_posix() != "CHANGELOG.node.md"]
    sources = [f for f in files if f.suffix.lower() in set(extensions)]
    known = set(nodes)
    expected = {node_path_for(s) for s in sources}
    return {
        "missing_required": [n for n in REQUIRED if not (root / n).is_file()],
        "source_files": sources,
        "node_files": nodes,
        "missing_nodes": [(s, node_path_for(s)) for s in sources if node_path_for(s) not in known],
        "orphan_nodes": [n for n in nodes if n not in expected],
    }


def create(path: Path, content: str) -> bool:
    """Never overwrites, and never writes through a link."""
    try:
        with open(path, "x", encoding="utf-8") as handle:
            handle.write(content)
    except FileExistsError:
        return False
    print(f"created {path}")
    return True


def init_project() -> None:
    for name in REQUIRED:
        create(ROOT / name, f"# {name}\n\nInitialized by Living Architecture Nodes.\n")
    for source, node in scan(ROOT)["missing_nodes"]:
        create(ROOT / node, NODE_TEMPLATE.format(name=source.stem, source=source.as_posix(), date=now_date()))


def check_project() -> int:
    found = scan(ROOT)
    problems = [f"missing required file: {name}" for name in found["missing_required"]]
    problems += [f"missing node file for {source.as_posix()}" for source, _ in found["missing_nodes"]]
    drafts = 0
    for node in found["node_files"]:
        text = (ROOT / node).read_text(encoding="utf-8-sig", errors="replace")
        for layer in ("static layer", "dynamic layer", "diagnostic layer"):
            if not re.search(rf"^#+ {layer}\s*$", text, re.I | re.M):
                problems.append(f"{node.as_posix()} missing heading: {layer}")
        drafts += bool(re.search(r"^(- )?TODO\s*$", text, re.M))

    print(f"{len(found['source_files'])} source file(s), {len(found['node_files'])} node file(s) looked at.")
    for node in found["orphan_nodes"]:
        print(f"note: {node.as_posix()} has no source file next to it")
    if drafts:
        print(f"note: {drafts} node file(s) still have TODO in them")
    if problems:
        print("Living Architecture Nodes check failed:")
        for problem in problems:
            print(f"- {problem}")
        return 1
    print("Living Architecture Nodes check passed. It looks at files and headings, not at whether the text is true.")
    return 0


def field(text: str, label: str) -> str:
    match = re.search(rf"^- {label}:[ \t]*(.*)$", text, re.I | re.M)
    return match.group(1).strip() if match else ""


def node_record(root: Path, node: Path, source: str) -> Dict[str, object]:
    """What the node file says about itself. What it doesn't say stays null or unknown."""
    text = (root / node).read_text(encoding="utf-8-sig", errors="replace")
    score = field(text, "Current health score")
    dirty = field(text, "Current dirty flag").lower()
    state = re.search(r"^#+ (?:Current )?stability state\s*\n+([^\n#]+)", text, re.I | re.M)
    stability = state.group(1).strip(" .").lower() if state else ""
    return {
        "name": node.name[: -len(".node.md")],
        "source": source,
        "node_file": node.as_posix(),
        "health_score": float(score) if re.fullmatch(r"\d{1,3}(\.\d+)?", score) and float(score) <= 100 else None,
        "dirty_status": dirty if dirty in {"clean", "dirty", "at-risk"} else "unknown",
        "stability": stability if stability in {"stable", "unstable", "under active change"} else "unknown",
        "diagnostic_summary": "See node file.",
    }


def export_project() -> None:
    found = scan(ROOT)
    sources = {node_path_for(s): s.as_posix() for s in reversed(found["source_files"])}
    nodes = [node_record(ROOT, n, sources.get(n, "")) for n in found["node_files"]]
    export = {
        "protocol": "Living Architecture Nodes",
        "version": "0.1.0",
        "exported_at": _dt.datetime.now(_dt.timezone.utc).isoformat(),
        "project": {"name": ROOT.name},
        "nodes": nodes,
        "nerve": {
            "dirty_nodes": [n["node_file"] for n in nodes if n["dirty_status"] == "dirty"],
            "at_risk_nodes": [n["node_file"] for n in nodes if n["dirty_status"] == "at-risk"],
            "cascade_map": [],
            "cross_node_patterns": [],
            "temporal_patterns": [],
            "likely_culprit_nodes": [],
        },
        "human_summary": "Scores and flags are copied from the node files. This tool did not check them. "
                         "Cascades, patterns and likely culprits are not worked out; read NERVE.md.",
        "suggested_investigation_order": ["ARCH.md", "relevant .node.md files", "NERVE.md", "CHANGELOG.node.md"],
    }
    out_dir = ROOT / EXPORT_DIR
    if out_dir.is_symlink():
        raise SystemExit(f"{out_dir} is a link; not writing through it")
    out_dir.mkdir(exist_ok=True)
    lines = ["# Living Architecture Nodes Diagnostic Summary", "", f"- Exported at: {export['exported_at']}",
             f"- Node count: {len(nodes)}", f"- Marked dirty: {len(export['nerve']['dirty_nodes'])}",
             f"- No score given: {sum(n['health_score'] is None for n in nodes)}", "", export["human_summary"], "",
             "## Suggested investigation order", "", "1. Read `ARCH.md`.", "2. Read relevant `.node.md` files.",
             "3. Consult `NERVE.md`.", "4. Review `CHANGELOG.node.md`.", ""]
    for name, content in (("living-architecture-nodes-export.json", json.dumps(export, indent=2) + "\n"),
                          ("living-architecture-nodes-summary.md", "\n".join(lines))):
        target = out_dir / name
        if target.is_symlink():
            raise SystemExit(f"{target} is a link; not writing through it")
        target.write_text(content, encoding="utf-8")
        print(f"wrote {target}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Living Architecture Nodes starter CLI")
    parser.add_argument("command", choices=["init", "check", "export"])
    args = parser.parse_args()

    if args.command == "init":
        init_project()
        return 0
    if args.command == "check":
        return check_project()
    if args.command == "export":
        export_project()
        return 0
    return 1


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except OSError as problem:
        raise SystemExit(f"stopped: {problem}")
