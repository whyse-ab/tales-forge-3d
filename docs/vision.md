# Vision

## Pitch

You walk into the Valley Inn and it's already busy. The people there remember your face, have their own plans and act on them.

## Why it exists

Tales Forge is Fredrik's development portfolio and the ice-breaker and wow-factor in interviews for consulting assignments. A 3D inn where the characters feel alive would show that craft well. Becoming a product is a bonus, not the goal.

The text game lives in [whyse-ab/ex-tales-forge](https://github.com/whyse-ab/ex-tales-forge). This repo is a separate spike for the 3D browser version ([decision 0001](decisions/0001-separate-repo-for-the-3d-spike.md)).

## Long-term architecture

- **Blood** draws the world, moves bodies and runs instant local behaviour: glances, gestures, chores and schedules. It compiles to WebAssembly and draws with WebGL2.
- **The Elixir/Phoenix server** of Tales Forge stays the brain: memory, trust, plans and voice.
- The two talk over **Phoenix Channels**: actions go up, and lines, intents and mood come down.
- Local behaviour covers the 1–3 seconds a model reply takes, so nobody freezes while waiting.
- The **server owns world state** and coarse positions, such as which spot or table a character is at. The **client owns** the frame loop, walking, collisions and smoothing.
- **One world.** The 3D game and the text game share character state, so memory and trust carry over.
- Later, Phoenix can serve the WebAssembly build as static files from the same Fly app.

```mermaid
flowchart LR
  P[Player] --> B[Blood client: world, bodies, local behaviour]
  B -- actions --> C[Phoenix Channel]
  C <--> S[Tales Forge server: memory, trust, plans, voice]
  C -- lines, intents, mood --> B
```

## Art direction

Mood board: [docs/art/moodboard.png](art/moodboard.png).

- Procedural and stylized: models, textures and animation generated in code, as in Blood World.
- Warm hearth light and candlelight inside, cold blue dusk through the windows.
- Pre-industrial clothes only: linen, wool and leather, flat-soled boots, pinned or tied cloaks.
- Speech appears as a small parchment scroll, with serif type and rubric red for the speaker.

### Palette

| Name | Colour |
|---|---|
| Hearth | `#f2a541` |
| Ember | `#c4622a` |
| Firelit oak | `#82572d` |
| Dark timber | `#3b2618` |
| Smoke | `#8c8178` |
| Snow | `#dce3ea` |
| Dusk blue | `#4d678c` |
| Night blue | `#1b2030` |
| Forest cloak | `#3f5f3a` |
| Parchment | `#efe4c9` |
| Ink | `#2a2016` |
| Rubric red | `#8e2a22` |
