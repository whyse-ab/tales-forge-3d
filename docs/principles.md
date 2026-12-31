# Principles

## North star: ETC, Easy To Change

Judge every change by one question: does it make the next change easier or harder?

## Rules

1. **No duplicated logic.** Every rule has one place. When it changes, you change it once.
2. **Small modules.** Each module does one job and has a name that says what it is in the game.
3. **Tests for behaviour.** Test what the player can observe. Keep pure unit tests (`blood test`) for rules such as collision, paths and state machines.
4. **Warnings are bugs.** A build with warnings is not done.
5. **No feature flags or parallel old and new paths.** New code replaces old code in the same PR; tests are the safety net.
6. **Pinned Blood compiler version.** Blood is early pre-alpha. The build script and CI use one recorded version, and changing it is its own change.
7. **Procedural assets in code.** Models, textures and animation are generated in code, not loaded from asset files.
8. **Plain English in player-facing text.** Use everyday words, such as "old mine tunnel" rather than specialist terms.
9. **Code is in English.** File and folder names, functions, uniforms, shader names and comments are in English. Blood World's Spanish names are not reused.
10. **Domain words in code follow ex-tales-forge docs/vocabulary.md.** [Tales Forge's vocabulary](https://github.com/whyse-ab/ex-tales-forge/blob/main/docs/vocabulary.md) is the single source; it is linked, not copied. Use its words, such as character, place, route, item, inventory, offer, fact, chronicle and turn. Avoid npc, person, location, room, session, pack, parent and child.

## Blood

1. **Character composition.** A character owns its parts; parts that vary are closed enums matched in place. Use traits only for real shared behaviour and services only when pluggability is really needed.
2. **Private state.** Keep state with invariants private to its home namespace; for example, only the skeleton's own functions change a pose.
3. **Separate pose from mesh.** Each frame, copy only small pose data, never mesh data; characters are rebuilt on the CPU every frame, and copies cost time in the stress scene.
4. **Opportunistic regrouping.** Regroup namespaces (for example under `rules.characters.*`) only when a PR is already working in that area; no rename-only PRs.
5. **Elixir boundary.** Blood types never cross to Elixir; the browser client talks to ex-tales-forge only through the Phoenix channel with text commands like `/go hearth`.
6. **Explicit states.** Use an enum when only one state can hold, instead of several booleans, and `Option` for a missing value instead of a sentinel such as 0 or -1.
7. **Named matches.** Match every variant of our own enums by name instead of using `_`, so the compiler flags a newly added variant.
8. **Honest failures.** Pass typed failures on to the caller that decides, and never use a fallback that hides a failure in a test or at a boundary.
9. **Borrow by default.** Read data through plain parameters or views such as `get_view`, and copy data only when you need an independent copy.

## Frame budget

The only performance gate is the Mac holding 60 fps or better in the stress scene and in the inn, measured by Fredrik ([decision 0037](decisions/0037-mac-is-the-target.md)). Record measurements in [decision 0018](decisions/0018-stress-scene-and-sun-shadows.md).
