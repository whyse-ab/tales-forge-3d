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
