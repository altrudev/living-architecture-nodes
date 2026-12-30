# Living Architecture Nodes

**A repository nervous-system protocol for AI-assisted software maintenance.**

Living Architecture Nodes gives every module in a multifile project its own architectural memory, tracks drift between intended and actual behavior, records diagnostic history where regressions happen, and exports context for humans or AI agents before source code is changed.

## Core idea

Modern codebases often fail because source files change faster than architectural memory. AI-assisted coding amplifies this problem: an agent can patch a file without knowing what that module is responsible for, what depends on it, what recently broke, or which hidden coupling has already been discovered.

Living Architecture Nodes addresses that by making architectural memory a required repository artifact.

Every multifile project contains:

- one `.node.md` companion file per module/component
- `ARCH.md` as the system map
- `CHANGELOG.node.md` as the cross-cutting iteration log
- `NERVE.md` as the central nervous-system hub
- a diagnostic export interface for AI/dev handoff

## Claim

Living Architecture Nodes is not general documentation. It is a maintenance protocol for synchronizing code, architecture, bug memory, dependency risk, and AI handoff context.

## Required files

```text
.node.md                       one companion file per module/component
ARCH.md                        system map; itself treated as a node
CHANGELOG.node.md              cross-cutting iteration log
NERVE.md                       central architecture nervous system
diagnostic export interface    command, script, or button that exports repository state
```

## Node layers

Each `.node.md` file contains three layers:

1. **Static layer** — purpose, responsibility boundary, dependencies, contracts
2. **Dynamic layer** — current stability, recent mutations, fragile points, warnings, performance and security notes
3. **Diagnostic layer** — append-only bug patterns, near misses, regression triggers, suspected hidden coupling

## Debug protocol

On any bug or regression:

1. Read `ARCH.md`.
2. Read the `.node.md` files for modules in the suspected blast radius.
3. Consult `NERVE.md` for cascade and pattern data.
4. Only then touch source code.

## Try it

`tools/lan.py` needs Python 3.9 or later and nothing else. Copy it into a project and run it from the project's folder:

```text
python3 tools/lan.py init      make the missing files, never overwriting one
python3 tools/lan.py check     list missing files and headings; exit code 1 when something is missing
python3 tools/lan.py export    write diagnostic-export/ for a person or an AI agent
```

It works on your computer only and sends nothing. It checks that the files are there and have the right parts. It can't
tell whether what they say is true.

## Repository contents

```text
SPEC.md
templates/
  node.template.md
  ARCH.template.md
  NERVE.template.md
  CHANGELOG.node.template.md
schema/
  diagnostic-export.schema.json
  adapter-request.schema.json
  adapter-result.schema.json
  adapter-receipt.schema.json
adapters/
  README.md
conformance/
  scanner/v0.1-cases.json      cases every scanner must agree on
examples/
  small-web-app/
tests/
  test_lan.py                  python3 -m unittest discover -s tests
tools/
  lan.py
NOTICE.md
TRADEMARK.md
LICENSE
```

## Status

This is the initial public specification package: **Living Architecture Nodes Protocol v0.1.0**.

## Author

Created by Valentyn Rukhaylo / Altru.dev.

Copyright 2026.


## Adapter contract

Official and compatible host surfaces can use the host-neutral Adapter Contract v1 in `adapters/README.md`. The public contract defines request/result/receipt semantics without publishing the proprietary Altru.dev product engine.
