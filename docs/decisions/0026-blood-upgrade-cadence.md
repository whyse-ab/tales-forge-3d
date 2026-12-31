# Blood upgrade cadence

**Decided by:** Fredrik, 2026-12-31, by assigning #72
**Issue:** #72, Upgrade Blood from 0.0.21 to 0.0.28

## Decision

- The 3D client moves from Blood 0.0.21 to Blood 0.0.28 in one PR, not one release at a time.
- From now on we upgrade Blood once a month, as one PR each time. We upgrade sooner only when a fix or a feature we need lands.
- The pin stays exact, so we never pick up a new Blood version by accident.
- If an upgrade changes how anything looks or performs, the PR stops and says so. It does not tune the look to match. The change becomes its own issue, unless Fredrik accepts it.

## Why

- Blood ships almost daily. A monthly upgrade keeps the work small and planned.
- None of the 306 renames in the Blood migration files touch our code.
