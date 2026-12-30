# Camera turns and zooms in fixed steps

**Decided by:** Fredrik, 2026-12-30, by assigning #30
**Issue:** #30, Camera: turn and zoom in steps, and show GPU time on the counter

## Decision

- The camera turns in 90° steps around the character. Each turn eases for 250 ms, and further presses wait in a queue.
- The camera has three fixed zoom steps: the whole space, the middle view and the close view.

## Why

- Four fixed views keep the three-quarter look readable, and the art only has to hold up from four sides.
- Three known framings are easy to test on the contact sheet and to light well.
