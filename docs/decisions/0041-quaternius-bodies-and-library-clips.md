# 0041: Quaternius bodies and library clips as authored for every character

Date: 2027-01-02
Status: Accepted
Supersedes: 0033, 0034, and the body and walk parts of 0039 and 0040

## Context

Our live foot planner and fitted motion-capture curves produced erratic walks with leg and foot twists. The Quaternius look test (#107, PR #109) confirmed that Quaternius bodies with GPU skinning read cleanly from the play camera.

## Decision

Every character in every scene uses a Quaternius Universal Base Character (free Standard) in a free Standard outfit (Male Ranger at 1.75 m, Female Peasant at 1.65 m), recoloured from its Look and scaled to its stature. Characters differ only in data and share one motion and posing implementation in `rules/motion.blood`.

All motions play directly from the Quaternius Universal Animation Library (`UAL1_Standard.glb`, root motion off) as authored:
- Stand: `Idle_Loop`
- Walk: `Walk_Loop`
- Run: `Jog_Fwd_Loop`
- Sit: `Sitting_Idle_Loop`
- Talk: `Idle_Talking_Loop`

Walk and run phase advances by metres walked divided by each clip's metres per cycle, measured at build time from foot contacts by `tools/convert_model.py`. Clips cross-fade over 0.2 s, with walk and run aligned at left-foot landing. Speed ramps over 0.2 s and facing turns toward travel direction at 360°/s. While a foot is down during a turn, the leg rotates about the hip so the sole stays at its landing point, releasing smoothly as the foot lifts. No other correction modifies the clips.

We delete the live foot planner, fitted gait curves, CMU motion-capture converter and data, code-built character bodies, and the CMU credit.

## Consequences

- Walking, running, standing, sitting, and talking share one source and one code path for every character.
- All character rendering uses GPU skinning with two shared rest meshes and one shared clip bank, removing per-frame CPU character mesh generation.
- The paid Source packs and Brenna's custom outfit and hair remain for #108.
