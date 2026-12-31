# 0040. Inn action clips and upper-body talk gestures

**Decided by:** Bobby, 2026-12-31, when building #94, which Fredrik assigned; updated 2026-12-31 after Fredrik's review decision
**Issue:** #94, Motion: inn actions from motion capture, seated patrons and talk gestures

## Decision

- `tools/convert_mocap.py` converts three pinned CMU BVH clips (at commit `09a07f54f3bb`) to 30 fps 16-bone frame data in `rules/motion_clips_data.blood`:
  - `sit` (`143_18`, frames `[15..90)`, 75 frames, 2.50 s, one-off)
  - `serve` (`80_27`, frames `[24..102)`, 78 frames, 2.60 s, one-off)
  - `talk_explain` (`18_08`, frames `[356..400)`, 44 frames, 1.47 s, closed loop with 6.69 deg seam)
- All three clips use CMU motion capture, so no Quaternius moves were added and no extra credit entry is needed.
- **Talk gestures:** while talk phase is `Waiting` or `Showing`, Brenna blends `talk_explain` (`18_08`) onto her upper body only (chest, head and arms) over 0.25 s in and 0.30 s out. Her legs keep their walk or idle pose. This replaces the hand-made waiting gesture. With `?freeze=1`, `rules.talk.frozen` holds the blend weight at zero so Brenna stays still while waiting.
- **Seated idle:** the seated guest and patrons keep today's seated sway. In `143_18`, each seated hold lasts only 28 frames (0.93 s) while the actor leans forward at 37 to 43 degrees to stand up again; the best upper-body sub-loop is 10 frames (0.33 s) with an 8.02 to 9.84 deg seam, which does not loop cleanly.
- **No signal, no action:** `sit` and `serve` are stored in `rules/motion_clips_data.blood` and rendered on side and play camera strips for review, but never played in the game until a game signal triggers them.

## Look review changes

- Talk uses `18_08` frames `[356..400)`. Brenna opens both arms and keeps both hands between her waist and shoulders. The review sheet also shows one play-view frame at middle zoom, at dusk, with Brenna talking behind the bar.
- Sit strips show the inn chair beside the inn table for the 1.75 m and 1.65 m looks. The chair and the patron are 0.60 m farther back from the table, which puts the table edge 0.90 m in front of the chair. The patron's head and chest stay clear of the table throughout the clip at both heights.
