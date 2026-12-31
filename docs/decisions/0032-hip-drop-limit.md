# Hip drop limit

**Decided by:** Fredrik, 2026-12-31, by assigning #87
**Issue:** #87, Bug: walking characters suddenly kneel (hip drop has no limit)

## Cause

- `rules.skeleton.reach_feet` lowered the hips until each leg reached its foot.
- When a foot target was farther away than the leg length, the hips dropped to ankle height.
- A planted foot falls behind the body after a long frame, while sliding along a wall or table, or after a sharp turn.

## Decision

- The hip drop is at most `MAX_HIP_DROP × scale × amount`, where `MAX_HIP_DROP = 0.090` reference units.
- A foot beyond the reach of its leg leaves the leg pointing at the target at full length. On the next update, `rules/footsteps.blood` starts a short new step for that foot. This step moves the foot far enough along its swing for the leg to reach it.
- The speed for step length is an exponential average of the frame speeds. Each moving frame gives the new speed the weight `dt / (0.20 + dt)`. The first frame of a walk sets the starting speed.

## How the cap was derived

- A measurement test on main read the hip drop from the eight phases of the gait strips, for the player and for Brenna, at `WALK_SPEED` (2.6 m/s).
- The largest drop was 0.0838 reference units. Sampling 128 phases of the stride and walking at 60 frames per second gave the same largest value.
- The cap is 0.090, the next higher hundredth. This adds a margin of 0.0062 reference units and keeps the normal walk unchanged.
- For the 1.75 m player, the cap is 0.100 m.

## Why

- Starting a new step brings a lagging foot back under the body. The cap is a safety net that keeps the hips high.
- Averaging the speed over several frames keeps the step length of slower walkers and limits the effect of one unusual frame.
