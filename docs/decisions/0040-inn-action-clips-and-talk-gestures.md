# 0040. Inn action clips and upper-body talk gestures

**Decided by:** Bobby, 2026-12-31, when building #94, which Fredrik assigned
**Issue:** #94, Motion: inn actions from motion capture, seated patrons and talk gestures

## Decision

- `tools/convert_mocap.py` converts six pinned CMU BVH clips (at commit `09a07f54f3bb`) to 30 fps 16-bone frame data in `rules/motion_clips_data.blood`:
  - `sit` (`143_18`, frames `[15..90)`, 75 frames, 2.50 s, one-off)
  - `drink` (`79_41`, frames `[30..102)`, 72 frames, 2.40 s, one-off; `79_41` raises and sips cleanly so alternative `137_26` was not needed)
  - `wipe` (`143_26`, frames `[22..138)`, 116 frames, 3.87 s, one-off)
  - `serve` (`80_27`, frames `[24..102)`, 78 frames, 2.60 s, one-off)
  - `talk_explain` (`18_08`, frames `[350..415)`, 65 frames, 2.17 s, closed loop with 2.41 deg seam)
  - `talk_directions` (`139_25`, frames `[36..156)`, 120 frames, 4.00 s, one-off)
- All six clips use CMU motion capture, so no Quaternius moves were added and no extra credit entry is needed.
- **Talk gestures:** while talk phase is `Waiting` or `Showing`, Brenna blends `talk_explain` (`18_08`) onto her upper body only (chest, head and arms) over 0.25 s in and 0.30 s out. Her legs keep their walk or idle pose. This replaces the hand-made waiting gesture. With `?freeze=1`, `rules.talk.frozen` holds the blend weight at zero so Brenna stays still while waiting.
- **Seated idle:** the seated guest and patrons keep today's seated sway. In `143_18`, each seated hold lasts only 28 frames (0.93 s) while the actor leans forward at 37 to 43 degrees to stand up again; the best upper-body sub-loop is 10 frames (0.33 s) with an 8.02 to 9.84 deg seam, which does not loop cleanly.
- **No signal, no action:** `sit`, `drink`, `wipe`, `serve` and `talk_directions` are stored in `rules/motion_clips_data.blood` and rendered on side and play camera strips for review, but never played in the game until a game signal triggers them.
