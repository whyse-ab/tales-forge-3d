# What to learn from Blood World

*Notes from studying [mormonnegro/blood-world](https://github.com/mormonnegro/blood-world) (Blood 0.0.21, WebAssembly + WebGL2). **Blood World has no licence**, so we record ideas and techniques in our own words and copy none of its code.*

## 1. Code structure for procedural assets

**How Blood World does it.**
All geometry is appended into flat `Vec<f32>` buffers via two builders:
- `nucleo/src/malla.blood`: general `Mesh` builder carrying an orthonormal transform (`Xf`), material ID, part ID, and primitives—bevelled `block`, `cube`, `cyl`, `tube`, `pipe`, `ring`, `ball`, `blob` (sphere-to-pillow), `loft` (cross-section stations with chamfered or rounded corners), `card` (foliage quad), and `smooth(threshold)` (averages vertex normals only across gentler angles, keeping hard creases crisp).
- `nucleo/src/escultor.blood`: turns Signed Distance Field (SDF) formulas into indexed meshes (`Body`) with normals, baked ambient occlusion (4-sample normal march), edge wear, and two-bone skinning weights.
- `nucleo/src/azar.blood`: deterministic seeded `hash`, value `noise`, and 3-octave `fbm`.
- Shared vs. per-place split: `motor/` holds the engine, camera, shaders, shared props (`motor/src/piezas.blood`), and UI; `nucleo/` holds pure rules and math with no browser FFI; each place lives in `escenarios/<name>/` with `mundo.blood` (heightfield, collisions, scatter) and `lugar.blood` (place-only props, 5 light presets, GLSL hooks). Each place compiles to its own standalone `.wasm` (`escenarios/armar.sh`).
- Tests: `nucleo/src/*_tests.blood` runs native `blood test` over pure rules (sandbox, boxes, campaign, night cycle, crafting, gardening, missions, refuge, and pose continuity in `poses_tests.blood`). `escenarios/probar.mjs` loads each compiled map WASM in Node to check walkability, landmark reachability, collisions, and camera occlusion.

**For us:**
- **Borrow:** Keep pure geometry/rules in `rules/` (native `blood test`) and WebGL2 in `inn/`; add seeded hash/noise, `loft`/`lathe`/angle-threshold `smooth`, and Node WASM checks per place.
- **Adapt:** Keep one client WASM and swap place data rather than compiling a 3 MB WASM per place.
- **Skip:** Full SDF meshing (`escultor.blood`) for now; lofted/lathed meshes plus shader detail are much simpler.

## 2. Shaders and lighting

**How Blood World does it.**
All 31 GLSL ES 3.00 shaders live as string constants in `motor/src/sombreado.blood`, assembled with Blood string interpolation so each place (`escenarios/<name>/lugar.blood`) can inject GLSL hooks for custom materials, water, foliage, motes, and horizon.
- **Procedural textures:** At startup, `motor/src/texturas.blood` builds one seamless 2D noise texture—R = low-frequency blotches, G = fine grain, B = ridged cracks—plus a texture array of procedural leaf cards (with colour bleeding under transparent pixels to avoid dark edges).
- **Lighting:** GGX PBR (`ray()`) with hemisphere ambient (`uSky`/`uLow`), directional sun/moon with PCF shadow map (`uSunMap`), drone spotlight shadow map, and up to **4 nearest warm point lights** (`uF[12..15]`, `#ff8a3a`, 13 m radius) for campfires and lanterns.
- **Time of day & fog:** Five `Hour` presets per place (`motor/src/luz.blood`) interpolate smoothly along a `0..1` clock, driving sun/moon, sky/ground fill, distance fog, height mist, and sun-scatter.
- **Post-processing:** HDR buffer -> dual-pass bloom (`DOWN_F`/`UP_F`) -> screen-space contact shadows (`HUSH_F`, skipped on phones) -> sharpening -> vignette -> ACES filmic tone mapping -> cool shadow tint, sRGB, and 1/255 dithering (`GRADE_F`). No flat toon ramp; stylization comes from palette, triplanar noise, and filmic grading.
- **Occlusion:** Props blocking the hero dither out (`see()`); buildings slice cleanly at 1.15 m with solid cut caps.

**For us:**
- **Borrow:** One shared 3-channel noise texture with triplanar sampling and derivative bump mapping (`bump()`); HDR bloom + ACES tone mapping (makes warm hearth glow sing against `#1b2030` blue dusk); 4-light point-light array; interpolating `Hour` presets (ideal for dusk/day gallery toggles).
- **Adapt:** Start with one shadow map (or none for an interior room) before adding SSAO.
- **Skip:** Per-place GLSL hook injection until we have multiple outdoor scenes.

## 3. Specific assets

**How Blood World does it.**
- **Fire & flicker:** Static hearth/campfire geometry (`motor/src/piezas.blood`, `motor/src/muebles.blood`) with glowing embers, topped by an additive camera-facing billboard quad (`FLAME_V`/`FLAME_F` in `motor/src/sombreado.blood`) using 4 `gl_VertexID` vertices and 2 scrolling noise layers tapering into HDR orange-yellow glow. Point lights flicker in `motor/src/partida.blood` via the product of two incommensurate sine waves per fire.
- **Rock & stone:** `rock()` in `motor/src/piezas.blood` slices a sphere grid with 18 Fibonacci-distributed random planes and calls `m.smooth(0.86)`, yielding crisp facets instead of blobby noise. `stone()` in `sombreado.blood` adds triplanar noise, cracks, and upward-facing moss.
- **Wood & furniture:** `motor/src/maderas.blood` builds walls and beams from bevelled planks with slight per-board jitter and 3 wood tones so nothing looks factory-made. `motor/src/materiales.blood` adds `lathe()` (revolved profiles for barrels, mugs, bottles) and `hose()` (swept curves for handles, ropes).
- **Water:** One quad at height `WATER` (`WATER_F`) sampling a precomputed depth texture (`WATER - terrain_y`), 3 scrolling normal-noise layers, Fresnel reflection, Beer-Lambert depth tint, sun specular, and animated shoreline foam at shallow depth.
- **Snow & mountains:** Horizon peaks are painted in the sky shader (`sierra()` in `sombreado.blood`) with 4-octave ridged noise blended into fog. Snow albedo in `escenarios/nieve/lugar.blood` stays below 1.0 so sunlight carves relief.
- **Human characters:** `nucleo/src/heroe.blood` sculpts a 16-bone human in bind pose; `BODY_F` swaps outfit fabrics via one `uDress` uniform (`motor/src/uniformes.blood`). Crucially, `person()` in `BODY_F` paints **eyes (with blinking), brows, mouth, rosy cheeks/nose, and stubble in the fragment shader** using bind-pose coordinates (`vO`)—readable faces with zero textures.
- **Particles:** Ambient motes/snow/fireflies (`MOTE_V`/`MOTE_F`) wrap around the player on the GPU via `gl_VertexID`; bursts (dust, leaves, splinters) use instanced billboards (`PUFF_V`/`PUFF_F`).

**For us:**
- **Borrow:** Noise-billboard flame + dual-sine flicker; plane-sliced faceted rocks; jittered planks and `lathe()` for barrels/mugs/tables; shader-painted faces in bind-pose space with uniform-driven hair/cloth colours from our character sheet; `sierra()` peaks outside the inn window; GPU-only hearth embers/dust motes.
- **Adapt:** Use a spline ribbon with scrolling flow UVs for rivers on sloped terrain, keeping the depth-foam and Fresnel look.
- **Skip:** 14 military uniforms and zombie shaders.

## 4. Performance and phones

**How Blood World does it.**
- **Size:** `robots.wasm` is 2.8 MB (~944 KB gzipped); each map is ~3.0 MB (~1.0 MB gzipped). Our spike is 22 KB gzipped.
- **Phone tier:** `choose()` in `motor/src/partida.blood` checks `Page.fine_pointer()`. Phones start in `lite` mode: 1024 shadow map (vs. 2048), 2x MSAA (vs. 4x), fewer PCF taps, quarter-res shadow terrain (`ground_low`), no SSAO, and 60% grass.
- **Battery-saver-aware auto-adjust:** `partida.blood` steps down resolution, grass (35%), and tiny-prop culling (`thrift = 1`) when slow—and **reverts** the drop if frame time doesn't improve by >5% while staying under 36 ms, recognizing a 30 fps Low Power Mode cap.
- **Draw calls:** Hardware instancing for repeated props, chunked frustum-culled terrain, and `gl_VertexID` quads for flames, sky, water, and motes.

**For us:**
- **Borrow:** Hardware instancing for repeated inn furniture, `gl_VertexID` quads, and `fine_pointer()` + battery-saver-aware auto-adjust once shaders grow heavier.
- **Skip:** Quarter-res shadow terrain and grass chunking until we build large outdoor maps.

## 5. Sandbox and tooling

**How Blood World does it.**
- **In-game sandbox:** `nucleo/src/arenero.blood` and `motor/src/arenero.blood` (5-tab overlay, key `P`) swap gear, time, enemies, and maps—built for gameplay testing, not isolated asset review.
- **Headless contact sheets:** `escenarios/foto.mjs` starts a local server, drives headless Chrome via URL query parameters (`hora=0.5&zoom=19&primera=1`), captures multiple views, and stitches them into one contact sheet (`hoja.png`).

**For us:**
- **Borrow:** The URL-driven headless contact sheet (`foto.mjs`) is ideal for our creative-director / developer loop—every asset PR can post a grid of seeds and light presets.
- **Adapt:** Build a dedicated **asset gallery page** (one asset on a plinth, seed slider, dusk/day/hearth light presets, turntable drag) rather than a gameplay sandbox panel.

## 6. Procedural sound

**How Blood World does it.**
Blood includes an `audio` standard library (`Score`, `Groove`, `Key`, `SwellCue`, `ModalSpec`, `BoomSpec`, `bounce_loop`). `sonido/src/sonido.blood` and `golpes.blood` compile to a separate 280 KB (~101 KB gzipped) `sonido.wasm` that synthesizes ambient loops, wind, footsteps, and fire crackle into PCM buffers played by `web/sonido.js`, with stereo pan and distance falloff in `motor/src/oido.blood`.

**For us:**
- **Borrow later:** A separate tiny `sound.wasm` for hearth crackle and tavern ambience fits our zero-asset portfolio story. Skip for now.

## 7. Risks and Blood limitations

From `escenarios/LEEME.md`, `motor/src/navegador.blood`, and `web/puente.js`:
- **Pre-alpha toolchain pinned to 0.0.21** plus external `clang`/`wasm-ld`; no file imports (shared namespaces).
- **No mutable globals** (state travels via a heap handle) and **no `/* */` comments** or trailing semicolons.
- **Explicit types/casts:** array literals and value-returning `if` need typed first elements (`[1.0f32, 2.0]`), manual `.to_f32()`/`.to_u64()`, and `u64` indexing.
- **GLSL in Blood strings:** `${...}` interpolates, no double quotes inside shader strings, strict ES 3.00 (`1.` not `1`, `fwidth`/`dFdx` fragment-only).
- **Effect-based FFI:** `motor/src/navegador.blood` declares `Gl` and `Page` as `extern service` effects (`needs { Gl }`), keeping `nucleo/` pure and natively testable.
- **iOS touch quirks:** `web/puente.js` blocks `gesturestart` pinch-zoom and guards against missed `touchend` events on iPhone Safari.

## Top 5 things to borrow first

1. **Shader-painted faces + uniform-driven colours (`BODY_F` / `person()`).** Paint blinking eyes, brows, mouth, and blush in bind-pose space, and drive hair, skin, and clothes from character-sheet uniforms. Fixes blocky faces for Brenna and guests with zero textures.
2. **Noise-billboard fire + dual-sine hearth flicker + bloom/ACES (`FLAME_F`, `GRADE_F`).** Replace the flat fire cone with a 2-layer scrolling flame, flickering warm point light, and HDR bloom + ACES tone mapping against `#1b2030` blue dusk.
3. **One seamless 3-channel noise texture (`texturas.blood`).** Generate blotches (R), fine grain (G), and cracks (B) at startup and reuse via triplanar sampling across stone, wood, barrels, and plaster.
4. **Angle-smoothed mesh primitives: `lathe()`, jittered planks, plane-sliced rocks (`malla.blood`, `piezas.blood`, `maderas.blood`).** Covers barrels, mugs, beams, tables, and faceted hearth stones in pure, testable Blood.
5. **URL-driven headless contact sheets (`escenarios/foto.mjs`) for our asset gallery.** Auto-render a grid of seeds and dusk/day presets on every asset PR so Slick can review each piece visually before merge.
