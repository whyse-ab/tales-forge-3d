# Mind in Elixir, body in Blood

**Decided by:** Fredrik, 2026-12-30
**Issues:** [ex-tales-forge #1356](https://github.com/whyse-ab/ex-tales-forge/issues/1356) (server) and [#20](https://github.com/whyse-ab/tales-forge-3d/issues/20) (client), the smallest test, "Could you stoke the fire?"

## Decision

- **Elixir decides what is true and what happens next:** the rules of the RPG, all game master activity, every character's mental activity (planning, decisions and what they say), and the Chronicle. The Elixir server lives in [whyse-ab/ex-tales-forge](https://github.com/whyse-ab/ex-tales-forge).
- **Blood decides how it looks and moves:** rendering, walking, collisions and animation.
- **The intents Blood sends are MudSpeak commands,** the game's existing command language in ex-tales-forge. There is no new intent protocol. A 3D action with a physical meaning sends the matching MudSpeak command over the channel: walking through a door or moving to a fixture (`/go`, alias `/walk`), taking (`/pick up`), giving (`/give`), buying (`/buy`), dropping (`/drop`) and looking (`/look`). Elixir validates it like a typed command and replies with facts, and Blood animates the result.
- **Free speech still goes through Jev.** Commands without a physical action, such as `/skills`, `/leads` and `/ask`, stay text-only.
- **Physical facts with game consequences** (in reach, can see, blocks the way) are confirmed by Elixir and never decided by the client alone.
- **Reflexes stay in Blood:** glances, stepping aside and idle gestures, so characters do not feel laggy.
- **One vocabulary:** the Blood code uses the same domain words as the Elixir code. [ex-tales-forge docs/vocabulary.md](https://github.com/whyse-ab/ex-tales-forge/blob/main/docs/vocabulary.md) is the single source and is not copied here.

## Why

- One owner of truth means the client cannot decide game facts, and the text game and the 3D inn cannot drift apart.
- Reusing MudSpeak means one command language and one set of validations for text and 3D play.
- Reflexes in Blood keep characters responsive while a decision travels over the network.
- The same words in both repos make the 3D world read as the game's own model, drawn.
