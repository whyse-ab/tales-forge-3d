# 0030. Planted feet and two-joint IK

**Decided by:** Fredrik, 2026-12-31, by assigning #74
**Issue:** #74, Motion: planted feet and two-joint IK, no more goose-step

## Decision

- Each walking character keeps two foot targets in world space in `rules/footsteps.blood`. A planted foot stays where it is. The other foot moves in a lifted arc to a spot ahead of the body.
- Distance walked drives the stride, and the speed sets the length of each step: 0.65 m for a 1.75 m character at player speed, shorter for slower walkers. Stop and turn-in-place steps use elapsed time, because the body stays at one spot.
- `rules.skeleton.two_joint` places each knee forward of the line from hip to foot. The hips sit just below the belt, and drop only as far as the legs need to reach the feet with a small bend.
- The player, Brenna and the stress walkers use the same footsteps. This replaces the time-based straight-leg swing.
- Joint fields are private to `rules.skeleton`. Its functions set poses within joint limits.

## Why

- Feet fixed in the world stay planted at every walking speed.
- One private skeleton API keeps every caller within the same joint limits.
