# 0023. Shared sight cut for the player and Brenna

**Decided by:** Fredrik, 2026-12-30, by assigning #56
**Issue:** #56, Look: beams and rafters overhead

## Decision

- The common space has an open roof of Dark timber `#3b2618` cross beams, rafters, wall plates, purlins and a ridge. The wall plates stand 0.30 m above the full wall height and stay in place above the low walls. The beams stay dark and brown at dusk.
- The roof follows the inner faces of the walls, and its pieces stop at the chimney. Its frames stand 16% of the span inside the long walls. Cross beams and rafters move beside the hearth, and the renderer cuts roof timbers that cover the hearth face.
- The sight cut from [0014](0014-dither-cut-between-camera-and-character.md) uses the same tube for the player and for Brenna. The inn review and the four camera reviews show this cut. The inn overview shows the full roof, with a clean edge where this cut removes roof timbers.
- In play view, the walls that face the camera define a line through the centre of the space. The roof hides the timbers on the camera side of this line and keeps the far-side rafters. Far-side timbers between the camera and the player or Brenna are also cut with the shared sight cut. The kept timbers end in clean edges (Fredrik, 2026-12-30).

## Why

- The open roof gives the common space a ceiling and depth while the low walls stay low.
- One rule keeps both the player and Brenna visible from every camera angle.
