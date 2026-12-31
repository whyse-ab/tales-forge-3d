# Character clothes and hair as shells

**Decided by:** Fredrik, 2026-12-30, by assigning #43
**Issue:** #43, Clothes and hair as shells: apron, cloak and hairline cap

## Decision

- Character hair uses one shared closed shell generator cut along a curved hairline across the forehead, temples and nape. Both `HairStyle.PinnedUp` (with wool tie and bun) and `HairStyle.Down` use this generator.
- Aprons and cloaks (standing and seated) use closed curved shells offset outside the underlying rounded torso, belt and skirt or tunic, with hugging shoulder straps for aprons.
- All hair, apron and cloak colours come from `Look` uniforms. The old box apron, box cloak, old `.Down` hair boxes and painted skull hair path are removed.

## Why

- Offset shells give crisp garment edges and smooth silhouettes without body-to-cloth seam hacks.
- One shared hair shell keeps future styles to parameter changes.
- Staying within 1,000–3,000 triangles per character keeps the inn fast when shadows draw every character twice. (Triangle budget superseded by [0037](0037-mac-is-the-target.md).)
