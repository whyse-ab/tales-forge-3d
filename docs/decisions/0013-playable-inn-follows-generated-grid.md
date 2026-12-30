# Playable inn follows the generated grid

**Decided by:** Fredrik, 2026-12-30, by assigning #14, which says that the grid decides where things are
**Issue:** #14, Replace the hand-built Valley Inn with the generated inn

## Decision

- The playable inn keeps the bar where `places/valley_inn.json` and the #13 generator put it: along the north wall in the north-west corner, beside the barrels on the west wall.
- Brenna stands north of the bar. The player talks to her from the south side of the bar. The player starts inside the main door, and the guest sits on a generated chair.
- The generated inn draws each grid cell as 0.75 m, so its common space has about the same floor area as the hand-built 12 × 9 m inn. The grid itself stays unchanged. Doorways remain 1 m wide.
- All walls are 3.6 m high, except the low south and east walls nearest the camera, which are 0.35 m high.
- The generator draws the open hearth and its brickwork as one hearth against a continuous wall. The fire and stone review cameras look at the side where the hearth opens.

## Why

- The #14 plan says that the bar is along the west wall, but the grid puts the bar along the north wall.
- The grid decides where things are. Moving the bar would make the 3D inn different from the adventure's inn grid.
- Fredrik asked on 2026-12-30 for the scale, wall height and prop density of the hand-built inn, and for the hearth to stand against a wall.
