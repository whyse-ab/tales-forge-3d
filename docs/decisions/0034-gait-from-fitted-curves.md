# 0034. Walking and standing from fitted curves

**Decided by:** Fredrik, 2026-12-31, by assigning #92; stride choice recorded by Case in #92
**Issue:** #92, Motion: walk and idle from curves fitted to motion capture

## Decision

- tools/convert_mocap.py fits a constant plus k Fourier harmonics to every channel of the corrected clips from [decision 0033](0033-cmu-mocap-clips.md): walk 137_29, frames [154..188), and idle 140_06, frames [2..50).
- The walk advances by distance over one stride. The idle advances by time over 1.60 s, and each character starts at its own point in the idle loop.
- Speed blends the idle and walk curves. The player, Brenna and the stress walkers use these curves, including skirt looks.

## Harmonic count and fit error

- Each clip uses one k for all of its channels. The fit starts at k = 1 and adds a harmonic while that harmonic lowers the largest joint-angle error by at least 1 degree. It stops at the first k where the next harmonic lowers that error by less than 1 degree, or below half the sample rate.
- The error is the largest absolute difference between the fitted curve and the corrected source frames.

| Clip | Frames | k | Largest angle error | Error with k + 1 | Largest hip offset error |
|---|---:|---:|---:|---:|---:|
| Walk 137_29 | 34 | 6 | 0.07888 rad (4.519°) | 3.820° | 0.00838 reference units |
| Idle 140_06 | 48 | 2 | 0.02812 rad (1.611°) | 1.037° | 0.00001 reference units |

## Stride

- The captured stride is 0.98566 reference units (0.9857 rounded to four decimals). The previous procedural stride was 2 × step_length = 1.1700 reference units at WALK_SPEED (2.6 m/s).
- The capture is the single source of the stride. rules.footsteps.STEP is half of WALK_STRIDE. Both the curve phase and the foot targets use this value, scaled by stature.
- At WALK_SPEED, the 1.75 m player walks 1.0966 m per stride and Brenna (1.65 m) walks 1.0339 m per stride.
- Below WALK_SPEED, the stride keeps the existing factor from [decision 0030](0030-planted-feet-and-two-joint-ik.md): stride = WALK_STRIDE × scale × sqrt(speed / WALK_SPEED). This keeps the shorter steps of slow walkers until #93 adds slow-walk curves.
- Above WALK_SPEED, the stride keeps the captured length and the character takes more frequent steps. This keeps both feet within reach at double speed. #93 adds a separate run.

## Free foot and planted feet

- The curves set the body, arms and hips, and the lift of the free foot during a walking step.
- The free foot moves in a straight horizontal line between its foot targets. The planting targets hold each planted foot at its world spot, and rules.skeleton.reach_feet moves the legs to those targets.
- MAX_HIP_DROP remains 0.090 reference units. At rest, the idle hips lower by the small amount that keeps both boots on the floor.
- The catch-up step from [decision 0032](0032-hip-drop-limit.md) remains. When both feet are beyond reach, the planted foot catches up first, and the other free foot lands beside the body.
- Settling steps after a stop keep their existing lift.

## Walking posture and clothes

- Before fitting, the walk hips, chest and head keep only their turn around the vertical axis. This keeps the shoulders and the eyes level through the loop.
- The arms of every walking look follow the arm bones. The lower cloak opens at the sides so the arms swing beside the body.
- While Brenna walks, her idle arm sway and walking gesture give way to the fitted arm curves.
- The skirt hem follows half of the forward and backward distance of the feet, and its depth keeps the ankles covered.

## Data layout

- rules/gait_curves_data.blood stores WALK and IDLE as constant arrays of f32.
- Each array has 51 rows: 16 bones × (pitch, yaw, roll) in radians, followed by the hips offset (x, y, z) in reference units. Bone 0, the root, is set by the game and its row is zero.
- Each row stores the constant, then the cosine and sine coefficients for harmonics 1 to k. WALK has 663 values and IDLE has 255 values.
- SWING stores 12 values: six sine coefficients for the lift of each free foot, over one swing.
- The same file stores the harmonic counts, the recorded errors, WALK_STRIDE, IDLE_SECONDS and LEFT_SWING_START, the phase that aligns the walk curve with the steps.
- rules/gait_source_tests.blood stores the corrected source frames for the fit-error test only. The release build leaves this test data out.
- python3 tools/convert_mocap.py --check verifies both generated files. CI also verifies that two runs produce identical files.
- The CMU credit and licence choices from #91 and #95 remain.

## Run recording (#104)

- The run is fitted to CMU clip 139_10, frames [160..171), rather than the alternative 104_01.
- 139_10 loops cleanly at 3.6474 m/s and has a clean flight phase: each foot swings for 0.71591 of the stride (RUN_SWING_SHARE), leaving both feet off the floor between steps.
- RUN_STRIDE_FACTOR (1.25) in rules/gait_curves_data.blood lengthens the captured run stride so flight covers more ground than the walk.
