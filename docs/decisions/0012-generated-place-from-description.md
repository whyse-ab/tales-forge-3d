# Generated place from a place description

**Decided by:** Fredrik, 2026-12-30, by assigning the issue with its recommended options
**Issue:** #13, Build the Valley Inn from a place description: spaces, openings, fixtures, materials and a seed

## Decision

- `places/valley_inn.json` holds the Valley Inn description in the game's place model (`fixtures`, `containers`, `exits`, real ids `valley_inn`, `tin_valley_village`, `inn_yard`, `bar_counter`, `innkeep`), the 20×20 grid from `valley_inn_z0.txt` and its legend, plus surface material hints and a seed.
- **How the description reaches Blood:** `build.sh` runs `tools/compile_place.py` to convert `places/valley_inn.json` into Blood data (`rules/valley_inn_data.blood`). There is no JSON parser in the browser, and `blood test` reads the data directly.
- **How openings snap to walls:** an opening takes its wall from the grid cell it sits on (north, east, south, west, or floor for stairs), and the generator cuts the wall run to fit.
- **One source for geometry and collisions:** `rules/place_gen.blood` generates continuous wall runs, openings, sized fixtures with seeded offsets and chairs facing their tables, and builds collision shapes directly from those drawn shapes. `inn/generated_space.blood` draws that output using the #8 surface texture and #9 shape helpers.
- **Legend and exits define the symbols:** the compiler converts the legend and the exits into a map from each symbol to a cell kind in `PlaceDesc`. An exit sets the kind for its symbol. The generator reads this map.
- **Shared props:** `inn/props.blood` draws the barrels, mugs, candles and chairs for both the hand-built and the generated inn.

## Why

- Keeping the description in JSON that mirrors the adventure files lets a later issue feed places from the server without changing the model.
- Generating Blood data at build time keeps the WebAssembly build small and lets `blood test` verify seeds, materials, collisions and safety rules natively.
- Snapping openings to wall cells and deriving collisions from the final drawn shapes guarantees walls meet openings without gaps and collisions stay in sync with what the player sees.
