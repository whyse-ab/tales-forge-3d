# 0005. Contact sheets for asset review

**Decided by:** Fredrik, 2026-12-29
**Issue:** #6, Contact sheets for asset review

## Decision

- CI uploads the contact sheet as a workflow artifact named `contact-sheet`. The job summary links to the run.
- The contact sheet script uses Chrome or Chromium, either on the CI runner or on the local computer, with software WebGL2.

## Why

- An artifact needs no public place to host the image, unlike a PR comment.
- Software WebGL2 gives the same image on every run. The script controls the browser through its built-in debugging interface, so the project needs no additional package dependencies.
