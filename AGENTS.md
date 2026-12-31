# Agent instructions

- While trying a look, run `./build.sh --quick` and render one contact-sheet view with `node tools/contact_sheet.mjs <asset>`.
- Run `node tools/contact_sheet.mjs gait` to render only the three gait strips. Add `brenna` to render Brenna.
- Run the full `./build.sh` once before pushing.
- After a look review, run at most one full build per round.
- CI makes the full contact sheet.
- Follow the code rules in [docs/principles.md](docs/principles.md).
- Pages shows the last push to any branch, so the PR under review or main; the HUD shows the short commit SHA, plus PR N or the branch name for a branch other than main.
