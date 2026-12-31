# 0029. Body-plan format and 16-bone humanoid skeleton

**Decided by:** Bobby, 2026-12-31, when building #73, which Fredrik assigned
**Issue:** #73, Motion: one body-plan format for all creatures, starting with the 16-piece humanoid skeleton

## Decision

- `rules/skeleton.blood` defines one general body-plan format for all creatures: a `BodyPlan` holds a list of `Bone` records in attachment order, where each bone stores `attached_to` (`-1` for the root bone), its `rest` offset from that bone, and its `length`.
- A `Joint` stores local Euler angles (`pitch`, `yaw`, `roll`) and an optional local `offset`. `solve` resolves every bone into a world-space `BoneTransform` (origin and orthonormal basis) using `Ry(yaw) * Rx(pitch) * Rz(roll)`.
- Only the 16-bone humanoid body plan ships now, with English names: `root`, `hips`, `chest`, `head`, `left_upper_arm`, `left_forearm`, `left_hand`, `right_upper_arm`, `right_forearm`, `right_hand`, `left_thigh`, `left_shin`, `left_foot`, `right_thigh`, `right_shin` and `right_foot`.
- All humanoid bone offsets and lengths derive from the single-sourced reference body constants in `rules/character_surface.blood` (`SHOULDER_X`, `SHOULDER_Y`, `HIP_X`, `HIP_Y`, `BELT_Y`, `BODY_TOP`, `HEAD_HEIGHT`) and scale with `Look.stature` through `rules.characters.scale_of`.
- Every rigid body part and every clothes and hair shell attaches to one bone. Legs split into thigh, shin and boot, and arms split into upper arm, forearm and hand, with knees and elbows straight in this change. Skirt looks carry the same leg bones under the skirt.
- All current standing and seated motion (stride swing, arm gestures, Brenna's idle sway and head turn, seated lean and side tilt) drives bone poses directly. The old fixed-offset posing is removed.
- Non-humanoid body plans (four-, six- and eight-legged creatures, snakes, eels and birds) stay out of this change until the game needs them.

## Why

- One bone hierarchy serves every future motion feature (planted feet, knee bend, hip bob, gestures) and later creatures without duplicating posing code.
- Rigid bone attachment matches the turned parts and shells without GPU skinning.
- Keeping all sizes in `rules/character_surface.blood` preserves one source of truth for stature scaling and surface shaders.
