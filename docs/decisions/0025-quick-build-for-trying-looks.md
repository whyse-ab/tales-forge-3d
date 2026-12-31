# Quick build for trying looks

**Decided by:** Fredrik, 2026-12-31, by assigning #70
**Issue:** #70, Quick build and single-view contact sheet for trying looks

## Decision

- `./build.sh --quick` compiles the place and builds `web/inn.wasm`. It skips `blood test`, `blood check` and `blood lint`. Use it with one contact-sheet view while trying a look.
- Run the full `./build.sh`, with all tests and checks, once before every push. CI runs the full build and makes the full contact sheet.

## Why

- The quick path makes the cheap way the easy way.
- The full build before each push and CI keep the project checked.
