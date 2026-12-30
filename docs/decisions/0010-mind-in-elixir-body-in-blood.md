# Mind in Elixir, body in Blood

**Decided by:** Fredrik, 2026-12-30
**Issues:** the plan issues for the smallest test, "Could you stoke the fire?"

## Decision

- **Elixir decides what is true and what happens next:** the rules of the RPG, all game master activity, every character's mental activity (planning, decisions and what they say), and the Chronicle. The Elixir server lives in [whyse-ab/ex-tales-forge](https://github.com/whyse-ab/ex-tales-forge).
- **Blood decides how it looks and moves:** rendering, walking, collisions and animation. Blood sends intents to Elixir, for example "the player walked to the bar" or "the player reached for the mug". Elixir turns intents into facts, and Blood animates the result.
- **Physical facts with game consequences** (in reach, can see, blocks the way) are confirmed by Elixir and never decided by the client alone.
- **Reflexes stay in Blood:** glances, stepping aside and idle gestures, so characters do not feel laggy.
- **One vocabulary:** the Blood code uses the same domain words as the Elixir code. [ex-tales-forge docs/vocabulary.md](https://github.com/whyse-ab/ex-tales-forge/blob/main/docs/vocabulary.md) is the single source and is not copied here.

## Why

- One owner of truth means the client cannot decide game facts, and the text game and the 3D inn cannot drift apart.
- Reflexes in Blood keep characters responsive while a decision travels over the network.
- The same words in both repos make the 3D world read as the game's own model, drawn.
