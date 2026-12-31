# 0016. Why Blood for the 3D client

**Decided by:** Fredrik, 2026-12-30
**Builds on:** [0002](0002-blood-spike-go-or-no-go.md) (the spike) and [0011](0011-mind-in-elixir-body-in-blood.md) (mind in Elixir, body in Blood)

## Decision

The 3D client stays in Blood, even though Blood is pre-alpha. Fredrik's four reasons:

1. **Functional.** Rules are pure functions over plain data. The walk, the place generator, the camera steps and the see-through cut are all tested in `rules/` without a GPU.
2. **Close to the metal, like Rust, C or C++.** No garbage collector and no virtual machine. Value types such as `Spot` and `Box2` are `@derive(Copy)` and copy bit by bit.
3. **A clear graph of function calls.** What calls what is visible and checkable, so the pure core and the edges that draw or talk to the server are easy to see.
4. **`needs` and `fails` in every signature.** A function that touches the GPU says `needs { Gl }`, and a function that can go wrong says which errors it raises. External dependencies show in the call structure, not in hidden state.

## Measured (v0.3.0)

| Measure | Result |
|---|---|
| `inn.wasm`, gzipped | 65 KB (194 KB raw) |
| Lines of Blood in `inn/` and `rules/` | 5,557 |
| Blood tests | 59 |
| Frame rate on Fredrik's Mac | 120 fps, the screen's refresh cap |
| CPU time per frame on that Mac | 0.2 to 0.3 ms |

The CPU time only covers sending the frame to the graphics card. GPU time per frame is added to the counter in #30.

## How the pre-alpha risk is fenced in

- CI installs exactly the Blood version in [0026](0026-blood-upgrade-cadence.md), now 0.0.28. A Blood upgrade is its own PR, following Blood's migration notes, and is never picked up by accident.
- ex-tales-forge never builds Blood. It downloads a pinned release (`TALES_FORGE_3D_VERSION` in its `Dockerfile`), so a broken client can't break the game server.
- The Elixir server owns the mind, the rules and the Chronicle (0011). If Blood stalled, we would rewrite one client, not the game.
