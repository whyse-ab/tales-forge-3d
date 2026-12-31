# Rounded character head

**Decided by:** Fredrik, 2026-12-30, by assigning #42
**Issue:** #42, Rounded character parts: round head, tapered limbs and flared skirt
**Supersedes:** [0009-brenna-face.md](0009-brenna-face.md)

## Decision

- Characters use a turned round head. The shader paints the face on the front hemisphere in head-local coordinates.
- The head, arms, hands, legs, torso and skirt are turned shapes with smooth normals, for standing and seated characters.
- The arm, hand, leg and torso sizes follow the character's Look. Each character has 1,000–3,000 triangles. (Triangle budget superseded by [0037](0037-mac-is-the-target.md).)

## Why

- Rounded shapes give stylised characters a smooth silhouette.
- The painted face keeps one Look uniform and needs no sculpted face geometry.
- Head-local coordinates keep the face on the front of the head when a character turns.
