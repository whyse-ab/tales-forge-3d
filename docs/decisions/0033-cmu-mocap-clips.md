# 0033. CMU motion capture clips on the 16-bone skeleton

**Decided by:** Bobby, 2026-12-31, when building #91, which Fredrik assigned
**Issue:** #91, Motion: convert CMU motion capture to our 16-bone clips, walk and idle

## Decision

- `tools/convert_mocap.py` downloads pinned BVH files from the cgspeed conversion of the CMU Graphics Lab Motion Capture Database at commit `09a07f54f3bbb58797325f009282d0b2048a2871` of `una-dinosauria/cmu-mocap`, verifies each file's SHA-256 hash, and caches downloads outside the repository keyed by commit and hash. No raw BVH or CMU source file is committed.
- CMU's 31 joints map to our 16 bones:
  - `LowerBack` + `Spine` + `Spine1` merge into `chest`.
  - `Neck` + `Neck1` + `Head` merge into `head`.
  - `LeftShoulder` / `RightShoulder` fold into `left_upper_arm` / `right_upper_arm`.
  - `LHipJoint` / `RHipJoint` fold into `left_thigh` / `right_thigh`.
  - Fingers, thumbs and toes are dropped.
- Coordinate system and rest-pose retargeting: CMU uses `+X` left, `+Y` up, `+Z` forward; our skeleton uses `-X` left, `+Y` up, `+Z` forward. The converter mirrors X (`M = diag(-1, 1, 1)`), removes root horizontal travel and heading yaw for in-place playback, and aligns each bone's CMU bind-pose direction (T-pose arms, splayed legs, shin-aligned foot up) onto our rest pose where arms and legs hang straight down.
- Compact storage format: `rules/motion_clips_data.blood` stores each frame as 51 `f32` values — 16 local Euler rotations `(pitch, yaw, roll)` in radians (matching `rules.skeleton.Joint` directly with zero runtime conversion) followed by the reference-scale hips offset `(x, y, z)`. Clips are stored once at stature scale 1 and scaled at playback with `rules.characters.scale_of(look.stature)`.
- Sample rate: 120 fps decimated by 4 to 30 fps (no interpolation).
- Selected clips and loop trims (30 fps indices starting from BVH frame 1):
  - `walk`: `137_29` ("Normal Walk", SHA-256 `8888d4e7d60ddea63a595ca7e54ac9c3f71772d70d6cec8237f0451695024bfa`), frames `[154..188)` (34 frames, 1.13 s, one full stride of `0.9857` reference units). Loop seam `6.15° <= 15.89°` max inner frame turn.
  - `idle`: `137_28` ("Normal Wait", SHA-256 `10ee250f5676265860a4fa4bad8c5d74af7116c038f9fea998e1bbd7f4d395ad`), frames `[134..246)` (112 frames, 3.73 s). Loop seam `9.91° <= 12.28°` max inner frame turn.
  - Why `137_28` replaced `140_06`: `140_06` ("Idle") drops its hips from `16.4` to `13.2` after ~2.1 s and stays low for the remaining 27.6 s. Inside the clean standing stretch (skipping the `9.57°` start jump at frame 0 to 1), no stretch of >= 0.5 s loops with seam <= max inner frame turn (best is `[25..40)` at 0.50 s with seam `1.41° > 0.99°`, and `[8..38)` at 1.00 s with seam `2.09° > 1.37°`).
- Flip fix and floor contact: after matrix-space retargeting, an Euler continuity pass selects the closest equivalent `(pitch, yaw, roll)` branch from frame to frame (reducing max per-frame turn from `28.18°` raw to `15.89°` for walk and `34.43°` raw to `12.28°` for idle). Each frame's hips vertical offset places the reference boot sole on `y = 0`, and `rules.motion_clips.pose_at` adjusts for look-specific boot geometry (such as Brenna's skirt boots) so boots stay on the floor within 5 mm and never sink below it.
- No runtime gameplay change ships in this PR; the new clips appear only on the review contact-sheet strips.

## Why

- Compiling generated Blood clip data keeps runtime loading zero-dependency (Principle 7).
- Storing `(pitch, yaw, roll)` in `f32` radians is both the smallest rotation form (3 floats vs 4 or 9) and identical to `rules.skeleton.Joint`.
- Proving the converted data on side, front and play-camera strips before replacing procedural playback isolates retargeting bugs from gameplay movement.
