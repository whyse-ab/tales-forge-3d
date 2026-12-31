# Stress scene and sun shadows

**Decided by:** Fredrik, 2026-12-30, by assigning #46
**Issue:** #46, Stress scene: 10 characters in a forest with leaves and shadows, measured

## Decision

- Measure the stress scene with the current characters before #42 and #43. The measurements set the per-character triangle budget for those issues. (Triangle budget superseded by [0037](0037-mac-is-the-target.md).)
- The stress scene uses the same place generator, characters and renderer as the inn.
- Leaves are cut-out cards. The scene pass and the shadow pass use the same leaf mask and discard the other pixels.
- One sun casts shadows with one depth pass. The shadows apply to the clearing, and the inn keeps its light.
- The sight cut (#29) applies to the camera view. The shadow pass keeps the full leaf shapes, so camera movement leaves the shadows unchanged.
- Measure on GitHub Pages. After #43, open the same URLs and add a second set of rows.
- Targets: at least 60 fps on the Mac. We build the full version and scale down for weaker devices only when needed (Fredrik, 2026-12-30). The iPhone is measured and recorded, and a separate issue follows if it drops below 30 fps. (iPhone requirement superseded by [0037](0037-mac-is-the-target.md).)

## Results

Default density: [`?scene=stress`](https://whyse-ab.github.io/tales-forge-3d/?scene=stress), with 30 trees and `leaves=1`.

Double density: [`?scene=stress&leaves=2`](https://whyse-ab.github.io/tales-forge-3d/?scene=stress&leaves=2), with twice the leaf cards.

Shadows off: [`?scene=stress&shadows=0`](https://whyse-ab.github.io/tales-forge-3d/?scene=stress&shadows=0) and [`?scene=stress&leaves=2&shadows=0`](https://whyse-ab.github.io/tales-forge-3d/?scene=stress&leaves=2&shadows=0).

| Device | Density | Shadows | FPS | CPU ms | GPU scene ms | GPU shadow ms | GPU glow ms | Triangles | Draw calls |
|---|---|---|---|---|---|---|---|---|---|
| Mac | Default | On | 120 (refresh cap) | 1.1 | 2.6 | 2.1 | 3.3 | 17,315 | 16 |
| Mac | Default | Off | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| Mac | Double | On | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| Mac | Double | Off | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| iPhone | Default | On | 50 | 1.3 | GPU n/a | GPU n/a | GPU n/a | 17,315 | 16 |
| iPhone | Default | Off | 60 | 1.9 | GPU n/a | GPU n/a | GPU n/a | 9,059 | 14 |
| iPhone | Double | On | not measured | not measured | not measured | not measured | not measured | not measured | not measured |
| iPhone | Double | Off | not measured | not measured | not measured | not measured | not measured | not measured | not measured |

Write **GPU n/a** when the browser has no timer queries.

### Shadow cost

The shadow cost is the difference between shadows on and shadows off at the same density.

| Device | Density | Shadow cost in FPS | Shadow cost in CPU ms | Shadow cost in GPU ms |
|---|---|---|---|---|
| Mac | Default | not measured | not measured | not measured |
| Mac | Double | not measured | not measured | not measured |
| iPhone | Default | 10 fps (50 vs 60) | -0.2 | GPU n/a |
| iPhone | Double | not measured | not measured | not measured |

### Rounded characters (#42)

| Device | Density | Shadows | FPS | CPU ms | GPU scene ms | GPU shadow ms | GPU glow ms | Triangles | Draw calls |
|---|---|---|---|---|---|---|---|---|---|
| Mac | Default | On | 120 (refresh cap) | 1.7 | 1.9 | 2.4 | 2.8 | 43,915 | 16 |
| iPhone | Default | On | 60 (same view as before #42; also 60 zoomed in) | 3.5 | GPU n/a | GPU n/a | GPU n/a | 43,915 | 16 |

Measured by Fredrik on 2026-12-30. The first table is the box characters before #42 (about 180 triangles each). With rounded characters, each character has about 1,500 triangles, and the shadow pass draws each one a second time. The iPhone went from 50 to 60 fps with more triangles, so triangles are not what limits it; the 50 was probably the phone warming up or other load, and the next run should confirm it.

### Clothes and hair as shells (#43)

| Device | Density | Shadows | FPS | CPU ms | GPU scene ms | GPU shadow ms | GPU glow ms | Triangles | Draw calls |
|---|---|---|---|---|---|---|---|---|---|
| Mac | Default | On | 120 (refresh cap) | 1.8 | 1.5 | 1.6 | 2.3 | 58,115 | 16 |
| Mac, after #60 and #61 | Default | On | 120 (refresh cap) | 2.0 | 1.9 | 2.6 | 2.9 | 60,851 | 16 |

From #43 on, the stress scene is measured on the Mac only (Fredrik, 2026-12-30).

### After human heights (#65) and patrons (#55), Mac

| Scene | Shadows | FPS | CPU ms | GPU scene ms | GPU shadow ms | GPU glow ms | Triangles | Draw calls |
|---|---|---|---|---|---|---|---|---|
| Stress (`?scene=stress`) | On | 120 (refresh cap) | 1.8 | 1.8 | 2.2 | 2.9 | 61,691 | 16 |
| Inn (default page) | None in the inn | 120 (refresh cap) | 2.5 | 2.8 | 0.0 | 3.4 | 40,407 | 11 |

The stress scene has no patrons or props, so the inn row is the one that shows what #55 costs. Glow is the largest pass in both.

### Five men and five women (#93)

New baseline for the stress scene with five men and five women on circles of 2.0 to 2.1 m radius ([decision 0039](0039-blended-gaits-from-fitted-curves.md)). Fredrik or Slick adds the Mac HUD numbers from the Pages build. The triangle count may change with the new looks.

| Scene | Shadows | FPS | CPU ms | GPU scene ms | GPU shadow ms | GPU glow ms | Triangles | Draw calls |
|---|---|---|---|---|---|---|---|---|
| Stress (`?scene=stress`) | On | pending | pending | pending | pending | pending | pending | pending |

## Why

- Leaves cause overdraw, and shadows draw the scene twice. These two parts are the main performance risks.
- Measurements give the frame budget a basis before we build the forest or combat.
- Cut-out leaves need no sorting and keep the alpha channel as the glow mask (decision 0014).
