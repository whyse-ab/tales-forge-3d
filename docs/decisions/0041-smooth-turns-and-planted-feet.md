# 0041. Smooth turns and planted feet for every walker

**Decided by:** Bobby, 2027-01-02, when building #110, which Fredrik assigned
**Issue:** #110, Motion: smooth turns and planted feet for every walker

## Decision

- `rules.footsteps.follow` turns the player, strangers and stress walkers toward their travel direction at up to 360 degrees per second (`TURN_RATE`).
- `rules.walk.control` changes walking speed between rest and a full walk over 0.2 seconds (`RAMP_TIME`). With keys, the character follows a curve while it turns.
- A planted foot keeps its landing position and direction until it lifts. The two-joint leg turns at the hip to reach that foot.
- `TURN_STEP` is 45 degrees. A settling foot turns at most 45 degrees in one step. During a sharp walking turn, the body turns only as far as its planted feet allow.
- A walking foot beyond the reach of its leg takes a normal step. Running keeps its existing recovery, because running is outside the scope of #110.

- From rest, the first step lasts as long as the 0.2 second speed ramp and is shorter than a steady step. The next steps grow to the full stride. A swing that has just begun continues instead of putting its foot down at once.

## Why

- Instant turns, twisted feet and short catch-up steps made the walk look like shuffling.
- One shared movement gives every character the same walk.
- The foot-holding idea and the limits of the foot-slide test come from ORC BLOOD. This project uses no code from that project.
