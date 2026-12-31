# 0038. Strangers, fixtures and arrivals come from place data

**Decided by:** Fredrik, 2026-12-31, by assigning #97
**Issue:** #97, Client: strangers, fixtures and arrivals come from place data

## Decision

- The place file names its serving character in `serving_stranger`. This field holds the character id that the server uses in commands, today `innkeep`. A place can omit this field.
- Each fixture uses its `id` from the place file as its stable name and maps that id to the `/go` text that the server sends. Arrival reports carry the index of the fixture in the place's fixture list.
- The rules compute the arrival spot beside a fixture. The place data stores only the side from which characters approach the fixture.
- The browser and ex-tales-forge keep the same `/go` and arrival text protocol.

## Why

- One client plays any place, and the Valley Inn is content (decision 0035).
- A second place in the tests has a different serving stranger and different fixtures. The computed arrival spots work for that place.
