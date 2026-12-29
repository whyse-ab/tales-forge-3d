# 0002. Blood spike: go or no-go

**Date:** 2026-12-29
**Status:** Recommendation. Fredrik decides.
**Issue:** #1, Spike: walk into the Valley Inn in 3D

## Recommendation

Go. Blood 0.0.21 builds the common room of the Valley Inn for the browser. The look, the characters, walking, collision, tap-to-go and Brenna's scroll all work. The download is far under the size target.

## What the spike shows

- The common room, seen from a three-quarter camera from above.
- Warm hearth light on the right and blue dusk light from the window on the left.
- WASD walks on desktop. A tap or click walks to that spot on the floor.
- Walls and furniture stop the player. The player slides along them.
- Brenna Holt stands behind the bar with an idle loop. One guest sits at the long table.
- The people are built in code and wear pre-industrial clothes: tunics, a pinned cloak, an apron and flat boots.
- When the player walks up to the bar, Brenna waits 1 to 3 seconds for the reply. While she waits, she glances and gestures. Then a parchment scroll shows her line.
- If the player walks away during the wait, Brenna goes back to her idle loop and shows no line.
- Add `?freeze=1` to the address to turn off the idle during the reply. This is the rule check.

## Measured results

Measured on the build computer (Linux x86-64, 8 cores, headless Chrome with software WebGL).

| Measure | Result | Target |
|---|---|---|
| Blood version | 0.0.21 | 0.0.21, or the newest that builds |
| `blood test` | 9 tests pass | all pass |
| `blood check`, `blood lint` | pass, 0 lint findings | pass |
| WebAssembly, gzipped | 21.9 KB | |
| WebAssembly plus page, gzipped | 24.6 KB | under about 5 MB |
| Cold build time, clean checkout | about 1.8 s | record |
| Lines of Blood | 1080, including 105 lines of tests | record |
| Frames per second, headless Chrome | 30 to 42, software rendering | 60 on a Mac |
| Mac Safari, Mac Chrome, iPhone Safari | not measured yet | 60 on a Mac, 30 on an iPhone |

The frame rate above comes from software rendering. It does not show the frame rate on a Mac or an iPhone. Fredrik can check those by hand with the fps counter in the top right corner.

## Rule check

With `?freeze=1`, Brenna stands still while the reply is on its way. Without it, she glances and gestures. The player sees the difference, so the idle during the reply is worth keeping. A unit test checks both cases.

## Blood problems and workarounds

1. **Native tests and the WebAssembly link flag.** The WebAssembly build needs the linker flag `--allow-undefined`. The native linker for `blood test` rejects that flag. Workaround: the rules live in the `rules` package with no FFI, and the browser build lives in the `inn` package.
2. **No mutable globals.** Blood has no mutable global variables for game state. Workaround: `std.hot.box_new` stores the game state and returns a handle. Each exported call takes the state out with `box_take` and puts it back with `box_put`.
3. **Float lists need a type.** A list such as `[-1.0, 1.0]` in a `for` loop has no type. Workaround: write `-1.0f32` for the first element.

## Not in this spike

Phoenix Channels, live AI, memory and trust, more places, sound and saving are out of scope, as the issue says. There is no preview deployment, because a static page on a local server is enough for the spike.
