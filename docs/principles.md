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

## Frame budget

To be set from the measurements in [decision 0018](decisions/0018-stress-scene-and-sun-shadows.md).
