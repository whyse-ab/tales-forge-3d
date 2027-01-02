# 0037. The Mac is the target, mobile is nice to have

**Decided by:** Fredrik, 2026-12-31, executive decision

Fredrik: "mobile is a nice to have and not a part of the main development effort."

## Decision

- The only performance gate is the Mac holding 60 fps or better, in the stress scene and in the inn, measured by Fredrik.
- The iPhone and mobile are nice to have. We measure them only if wanted, they never block a change, and no design is limited for them.
- Per-character triangle budgets are dropped, including the 1,000–3,000 triangles in [0020](0020-character-clothes-and-hair-as-shells.md) and [0019](0019-rounded-character-head.md). Detail is limited only by the Mac gate.

## Why

- Character detail is a priority, and the Mac has room for more of it.
- The latest Mac stress row in [0018](0018-stress-scene-and-sun-shadows.md#after-human-heights-65-and-patrons-55-mac), after human heights (#65) and patrons (#55), shows 120 fps (refresh cap) at 61,691 triangles and 16 draw calls. The inn in the same run held 120 fps at 40,407 triangles and 11 draw calls.

## Stress baseline for a crowd (#116)

Fredrik opens `?scene=stress&characters=50`, then 100 and 200, with the default trees, leaves, seed and shadows. After the counter settles, Fredrik records its values and the first character count where the frame rate drops below 60 fps, when this occurs.

**Fredrik measures on Mac**

Measured on Pages, PR 119 build f6c7e11, 2027-01-02 15:56 CET. 50 and 100 characters hold 120 fps (refresh cap), and 200 characters drop to 85 fps, so the frame rate did not drop below 60 fps.

| Characters | fps | CPU ms | GPU scene ms | shadow ms | glow ms | triangles | draw calls |
|---|---|---|---|---|---|---|---|
| 50 | 120 | 0.9 | 3.8 | 0.7 | 5.3 | 2.5 M | 105 |
| 100 | 120 | 2.2 | 15.3 | 10.0 | 5.1 | 5.2 M | 205 |
| 200 | 85 | 11.4 | 15.2 | | | 10.4 M | 405 |
