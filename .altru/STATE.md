# STATE - living-architecture-nodes
Updated: 2026-12-30, VPS

## Now
Protocol v0.1.0 with a working starter tool, conformance cases and tests, on branch altru/finish.

## Last session
- tools/lan.py passed a project it had not looked at when a folder above it was called "build". Fixed.
- `export` made the next `check` fail, and gave every node a score of 0. Fixed; a missing score is now null (schema changed).
- Took in PR #1 (scanner cases); the tool runs them.

## Next
1. Merge, then tag v0.1.1.

## Gotchas
- The Action and the VS Code extension pin commit 374824c of conformance/. Merge with a merge commit, not a squash.
- Tests: python3 -m unittest discover -s tests
