# 0039. Blended gaits from fitted curves

**Decided by:** Fredrik, 2026-12-31, by assigning #93
**Issue:** #93, Motion: slow walk, run, start, stop, turns and the woman walk from fitted curves

## Decision

- tools/convert_mocap.py fits slow walk 91_10, run 139_10 and woman walk 144_33 as in [decision 0034](0034-gait-from-fitted-curves.md). Each clip has its own curves, stride and measured speed.
- The game interpolates the curves and the stride by speed. The blend points are idle (0 m/s) and the measured speed of each clip: slow walk 0.5195 m/s, woman walk 0.70959 m/s or walk 0.96757 m/s, and run 3.6474 m/s.
- Every look with WOMAN_STATURE uses the woman walk from the same stature field that sets its height.
- Starting blends from idle into the moving gait over the first half step. Stopping blends back to idle while the feet settle. A standing character that turns steps its feet round with the settling steps, and its upper body follows the idle curves.
- A walking foot beyond the reach of its leg starts a short new step in the same frame, which keeps the boots on the floor through sharp corners.
- Above 1.4 m/s, the character blends into running flight. Each running foot swings for the part of the stride measured in run 139_10 (0.71591), so both feet leave the floor between steps. At running speed, the stride is 1.25 times the captured running stride (1.50264 reference units). Walking up to 1.4 m/s keeps the captured stride blend.
- The running body leans 10 degrees forward, the head stays level, and bent arms pump against the legs. Brenna swings both arms a little away from her skirt, with a smaller swing than the man's walk.
- The player walks at 1.4 m/s. The stress scene has five men and five women walking circles of 2.0 to 2.1 m radius at 0.52 to 0.57 m/s.

## Why

- Each speed shows the captured motion that fits it, with smooth changes between speeds.
- One stride rule gives the player and every other character the same stride and cadence at the same speed.
- Wider paths let the stress walkers walk instead of turning on the spot.
