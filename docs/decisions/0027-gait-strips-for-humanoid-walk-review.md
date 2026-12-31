# Gait strips for humanoid walk review

**Decided by:** Fredrik, 2026-12-31, by assigning #77
**Issue:** #77, Motion: gait strips on the contact sheet

## Decision

- The contact sheet shows the walk of a humanoid in three strips of eight frames: close side view, close front view and play camera at middle zoom.
- The strips reuse the frozen review path (`inn_review`).
- Build order for motion: #77, #73, #74, then #76. #75 waits for Fredrik's answer on non-humanoid creatures.
- Strips show humanoids until the game has other creatures.

## Why

- Frozen frames give the same strips on every run, so reviewers can compare changes to the walk.
- A close side view shows the feet and legs clearly. The play camera shows what the player sees.
