# Brenna's face

**Superseded by:** [0019-rounded-character-head.md](0019-rounded-character-head.md)

**Decided by:** Fredrik, 2026-12-30, by approving the issue with its recommended options
**Issue:** #10, Brenna's face: eyes, brows, mouth and blush painted by the shader, with blinking

## Decision

- Keep the cube head and only paint the face in the shader.
- Pass each head's own coordinates and facing to the shader, so one face shader works for standing and seated characters.

## Why

- Keeping the cube head makes the change small. A rounder head can be a separate issue if Slick wants it.
- Head coordinates turn with the head, so the face stays on the front of the head when a character glances.
