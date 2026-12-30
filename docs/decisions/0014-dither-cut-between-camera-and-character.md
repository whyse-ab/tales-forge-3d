# Dither cut between the camera and the character

**Decided by:** Fredrik, 2026-12-30, by assigning #29
**Issue:** #29, Camera: keep the character visible with a dither cut and a follow camera

## Decision

- The shared solid-surface shader discards pixels in a soft tube from the character's chest to the camera, with a stable screen-space dither pattern.
- The first metre in front of the chest stays solid. The character, Brenna and the floor stay solid.
- The camera follows the character at the same three-quarter angle and stops at the edge of the space. R centres the camera at once. Near the outer edges, the camera moves past that limit only as far as needed to keep the character on the screen.

## Why

- The renderer uses the alpha channel as the fire's glow mask. A dither cut keeps that mask and needs no sorting or alpha blending.
- Two position uniforms serve every solid surface, so the cut works per pixel for walls, beams and fixtures.
