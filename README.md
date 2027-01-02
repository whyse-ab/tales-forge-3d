# Valley Inn 3D

The Valley Inn from [Tales Forge](https://github.com/whyse-ab/ex-tales-forge), as a 3D browser game written in [Blood](https://blood-lang.org).

> You walk into the Valley Inn and it's already busy. The people there remember your face, have their own plans and act on them.

## Play

Play the spike at [The Valley Inn on GitHub Pages](https://whyse-ab.github.io/tales-forge-3d/).

## Status

Spike. The first step is to find out whether our look and our characters work in Blood, in the browser only. See the [open issues](https://github.com/whyse-ab/tales-forge-3d/issues), [decision 0002](docs/decisions/0002-blood-spike-go-or-no-go.md), and our [Blood World research notes](docs/research/blood-world.md).

## Build

You need Blood 0.0.28, `clang` and `wasm-ld`. If `clang` or `wasm-ld` is not on your PATH, set `BLOOD_CC` and `BLOOD_WASM_LD`.

```
./build.sh
```

The script runs `blood test`, `blood check` and `blood lint`, then writes `web/client.wasm`.

While trying a look, use `./build.sh --quick` and render the one view you are changing. Run the full `./build.sh` once before pushing. CI makes a contact sheet with the core views and the views affected by the changed files.

To render one asset, run `node tools/contact_sheet.mjs <asset>`. Valid names: `inn`, `fire`, `stone`, `wood`, `brenna`, `south-wall`, `bar`, `camera-0`, `camera-90`, `camera-180`, `camera-270`, `stress`, `stress-under`, `gait`.

## Run

```
cd web && python3 -m http.server 8123
```

Open http://localhost:8123/.

- Desktop: walk with WASD or the arrow keys. Hold Shift to run. Click to go to a spot. The Run button on the screen changes between walking and running for keyboard and click movement. Press Q or E to turn the camera by 90°. Use the scroll wheel or + and − to change between three zoom steps: the whole space, the middle view and the close view. Press R to centre the camera on the character.
- Phone: tap to go to a spot. Pinch to change the zoom. The ↺ and ↻ buttons turn the camera.
- Walk up to the bar to talk to Brenna.
- When you are connected to Tales Forge, click or tap the hearth or the bar counter to walk to it.
- Add `?freeze=1` to the address to see Brenna stand still while she waits for the reply. The hearth fire, its light, the smoke haze and the glow also stay at a fixed moment, and the characters keep their eyes open. The patrons stay at a fixed moment in their idle movement.

## Measuring the stress scene

Open `?scene=stress` to see 50 characters walking and running among 30 trees in a 20 × 20 m clearing. About a quarter of the characters run. The seed chooses each character's body, outfit and colours.

- `characters` sets the number of characters, from 1 to 200. The default is 50. A value above 200 gives 200. Zero, a negative number or text gives 50, and the counter says so.
- `trees` sets the number of trees, from 0 to 120. The default is 30.
- `leaves` multiplies the leaf density, from 0 to 8. The default is 1, and 2 gives double density.
- `seed` sets the seed of the clearing. The default is 1.
- `shadows=0` turns off the sun shadows and skips the shadow pass.
- `asset=stress&seed=1` shows the whole clearing from the play camera, with the canopy cut away over the characters. `asset=stress-under&seed=1&light=neutral` shows a view from under the trees in neutral light.
- Run `node tools/contact_sheet.mjs stress` to make a contact sheet with only these two views.

The counter shows fps, CPU time, GPU time for the scene, shadow and glow passes, triangles and draw calls. In the stress scene, the counter also shows the number of characters. The triangle and draw call counts include every pass in the frame. The counter shows **GPU n/a** when the browser has no timer queries.

## Reviewing assets

Open `?asset=inn&seed=2&light=neutral` to see one asset from a fixed camera at a fixed time.

- `asset=inn` shows the whole inn, generated from `places/valley_inn.json`.
- `asset=fire` shows the hearth close up.
- `asset=stone` shows the hearth rocks close up.
- `asset=wood` shows the barrels, mugs and planks close up.
- `asset=brenna` shows Brenna's face and upper body close up.
- `asset=south-wall` shows the character beside the low south wall in the play view.
- `asset=bar` shows the character behind the bar in the play view.
- `asset=camera-0`, `asset=camera-90`, `asset=camera-180` and `asset=camera-270` show the play view at the middle zoom from four angles.
- `asset=gait` shows one walking character on a plain floor, frozen at a chosen point in its stride. `view=side`, `view=front` and `view=play` select the camera. `phase` takes a number from 0 to 1 across one full stride. `character=brenna` shows Brenna; the default character is the player.
- `seed` takes a whole number from 0 to 4294967295. The seed changes the flagstone floor, the chairs of the patrons, the props, the shape of the flame, the surface texture, the planks, the hearth rocks, the blink timing, and the shades of Brenna's hair and apron.
- `light=dusk` uses the normal lighting and is the default when `light` is absent. `light=neutral` uses neutral white light for review only, so each asset keeps its own colours.

An unknown asset, an unknown light or a missing seed shows the normal game.

To make a sheet locally, use Node 24 and Chrome or Chromium:

```
./build.sh
node tools/contact_sheet.mjs
```

Without an asset name, the script draws the core views and the views affected by files changed from `origin/main`. The table in `tools/contact_sheet.mjs` maps each view to those files. Run `FULL_CONTACT_SHEET=true node tools/contact_sheet.mjs` to draw every view. In CI, the `full-contact-sheet` pull request label does the same.

The script writes `contact-sheet.png` in the repository root. It shows the inn, the generated inn, the fire, the stone, the wood and Brenna, at dusk and in neutral light. Each asset has four seeds. One tile is labelled **extreme** and uses an existing seed at the edge of the asset's range. The seed definitions are in `tools/contact_sheet.mjs`. You can open each extreme seed in the browser like any other seed. The strip above the tiles shows the [mood board](docs/art/moodboard.png) and its palette as a reference. The palette comes from `docs/vision.md`.

The full contact sheet ends with gait strips of the player: a close side view, a close front view and the play camera at middle zoom. Brenna has a close side view and a close front view. Each walking strip has eight frames across one full stride. Two more strips show the player starting and stopping. Coloured marks show the feet on the ground, within 5 mm of the floor. Run `node tools/contact_sheet.mjs gait` to render only these strips, or `node tools/contact_sheet.mjs gait brenna` to render Brenna.

Pull requests that change assets, the mood board, its palette or their tools run the **Contact sheet** workflow. For pull requests from this repository, the workflow stores the image on the `contact-sheets` branch and shows it in one pull request comment. Each new push updates that comment. Pull requests from forks provide their sheet as a downloadable `contact-sheet` artifact, which is also available for every run.

## Layout

- `rules/`: the place, the camera, collision, click-to-go walks, Brenna's talk, blinking, the surface texture, the meshes and the prop and character shapes, with unit tests.
- `client/`: the browser build. It builds the space in code and draws the space and the characters with WebGL2.
- `web/`: the static page and the JavaScript host that connects Blood to WebGL2.

## Docs

- [Vision](docs/vision.md): the pitch, why it exists, the long-term architecture and the art direction.
- [Principles](docs/principles.md): how we build here.
- [Decisions](docs/decisions/README.md): one short file per decision.
- [Mood board](docs/art/moodboard.png): the look we are aiming for.
- [Plan template](.github/ISSUE_TEMPLATE/plan.md): every plan issue follows it.

## Reference

[Blood World](https://github.com/mormonnegro/blood-world) shows what a 3D game in Blood can do. It has no licence of its own, so we learn from its structure and do not copy its code.

## Credits

Quaternius: Universal Base Characters, Modular Character Outfits - Fantasy and Universal Animation Library (Standard), https://quaternius.com. See [credits/quaternius](credits/quaternius/README.md).
