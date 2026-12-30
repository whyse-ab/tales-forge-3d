# Stress scene and sun shadows

**Decided by:** Fredrik, 2026-12-30, by assigning #46
**Issue:** #46, Stress scene: 10 characters in a forest with leaves and shadows, measured

## Decision

- Measure the stress scene with the current characters before #42 and #43. The measurements set the per-character triangle budget for those issues.
- The stress scene uses the same place generator, characters and renderer as the inn.
- Leaves are cut-out cards. The scene pass and the shadow pass use the same leaf mask and discard the other pixels.
- One sun casts shadows with one depth pass. The shadows apply to the clearing, and the inn keeps its light.
- The sight cut (#29) applies to the camera view. The shadow pass keeps the full leaf shapes, so camera movement leaves the shadows unchanged.
- Measure on GitHub Pages. After #43, open the same URLs and add a second set of rows.
- Targets: at least 60 fps on the Mac and at least 30 fps on the iPhone.

## Results

Default density: [`?scene=stress`](https://whyse-ab.github.io/tales-forge-3d/?scene=stress), with 30 trees and `leaves=1`.

Double density: [`?scene=stress&leaves=2`](https://whyse-ab.github.io/tales-forge-3d/?scene=stress&leaves=2), with twice the leaf cards.

Shadows off: [`?scene=stress&shadows=0`](https://whyse-ab.github.io/tales-forge-3d/?scene=stress&shadows=0) and [`?scene=stress&leaves=2&shadows=0`](https://whyse-ab.github.io/tales-forge-3d/?scene=stress&leaves=2&shadows=0).

| Device | Density | Shadows | FPS | CPU ms | GPU scene ms | GPU shadow ms | GPU glow ms | Triangles | Draw calls |
|---|---|---|---|---|---|---|---|---|---|
| Mac | Default | On | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| Mac | Default | Off | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| Mac | Double | On | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| Mac | Double | Off | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| iPhone | Default | On | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| iPhone | Default | Off | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| iPhone | Double | On | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| iPhone | Double | Off | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |

Write **GPU n/a** when the browser has no timer queries.

### Shadow cost

The shadow cost is the difference between shadows on and shadows off at the same density.

| Device | Density | Shadow cost in FPS | Shadow cost in CPU ms | Shadow cost in GPU ms |
|---|---|---|---|---|
| Mac | Default | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| Mac | Double | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| iPhone | Default | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| iPhone | Double | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |

### Rounded characters (#42)

| Device | Density | Shadows | FPS | CPU ms | GPU scene ms | GPU shadow ms | GPU glow ms | Triangles | Draw calls |
|---|---|---|---|---|---|---|---|---|---|
| Mac | Default | On | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |
| iPhone | Default | On | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik | to be measured by Fredrik |

## Why

- Leaves cause overdraw, and shadows draw the scene twice. These two parts are the main performance risks.
- Measurements give the frame budget a basis before we build the forest or combat.
- Cut-out leaves need no sorting and keep the alpha channel as the glow mask (decision 0014).
