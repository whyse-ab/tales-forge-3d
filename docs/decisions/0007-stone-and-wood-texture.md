# Stone and wood texture

**Decided by:** Fredrik, 2026-12-29, by approving the issue with its recommended options
**Issue:** #8, Stone and wood texture: one noise texture for stone, plaster and wood

## Decision

- Each vertex stores a material id. The shader uses this id to set how strongly each channel of the texture shows.
- Blood generates one seamless 256 by 256 texture once, at startup. Stone, plaster and wood share it through triplanar sampling.

## Why

- Storing the material with each vertex sets the look of a surface where the surface is built.
- One shared texture of this size gives the inn detail and keeps startup short.
