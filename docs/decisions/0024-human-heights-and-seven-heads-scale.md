# Human heights and seven-heads scale

**Decided by:** Fredrik, 2026-12-30, by assigning #65
**Issue:** #65, Look: human heights, men 1.75 m and women 1.65 m, seven heads tall

## Decision

- Every `Look` carries `stature: f32` in metres instead of a sex flag. `MAN_STATURE` is `1.75` and `WOMAN_STATURE` is `1.65`. Brenna uses `WOMAN_STATURE`; `player_look()` and `guest_look()` use `MAN_STATURE`. Values below `MIN_STATURE` (`0.50`) or `NaN` clamp to `MIN_STATURE`.
- One shared seven-heads reference body (`HEAD_HEIGHT = 0.22`, `REFERENCE_HEIGHT = 1.573`, slimmer shoulders and arms) replaces the six-heads build from #57. `standing` and `seated` scale each character mesh uniformly by `scale_of(look.stature)`.
- `inn/characters.blood` receives this scale in `u_eyes.y` and divides head and body offsets by it. All body constants stay single-sourced in reference units.
- Seated height comes from the chair (`SEAT_HEIGHT = 0.49`). `seated` pins the scaled upper body to `SEAT_HEIGHT` and adjusts only the lower leg length to reach the floor, so both men and women sit on the chair with elbows near the `0.82` m table top.
- Camera follow height (`CHEST = 1.2`), Brenna's review shot (`y = 1.38`), and the roof sight cut (`BODY_LOW = -1.0`, `BODY_HIGH = 0.5`) follow the new head height.

## Why

- Seven-heads human proportions read cleanly beside the tables, chairs and 3.6 m walls.
- One numeric `stature` field lets future characters use any height without new rules.
- Scaling one reference body keeps mesh, shell and shader rules in one coordinate system.
- Adjusting only seated lower leg length keeps every stature on the chair seat and at table height without changing furniture sizes.

## Supersedes

- Supersedes the six-heads stocky character proportions from #57.
