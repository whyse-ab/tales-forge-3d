# 0036. Borrowing from Bloodlathe

**Decided by:** Fredrik, 2026-12-31
**Related issues:** #93, #94, #76

## Decision

We do not use [Bloodlathe](https://github.com/Sstobo/bloodlathe), which is MIT-licensed, as our character pipeline. We tested it on our innkeeper Brenna and will keep building characters in our own code. We borrow the ideas below, and copy code only with credit.

- The faces split, and the bodies came out squat and malformed.
- Its default lighter model is about 6,000 triangles. That alone would not rule it out, since the Mac at 60 fps is the only performance gate ([decision 0037](0037-mac-is-the-target.md)); the look is what rules it out.
- It uses 65 bones with smooth skinning, while we use 16 bones that move rigid parts.

## What we borrow

- **Walk set by the body**, after #93. Each character's weight and pace change how it stands and walks, on top of the fitted curves ([decision 0034](0034-gait-from-fitted-curves.md)). See its `engine/play/moves/body.blood`.
- **Ready-made moves** as a candidate for the inn actions in #94 (sit, talk, drink) and later for combat. The source is the free Standard editions of Universal Animation Library 1 and 2 by [Quaternius](https://quaternius.com), licensed under [CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/). We map any moves we use to our 16 bones. Check drinking separately: the library has sitting and talking moves, but no dedicated drinking move.
- **Ragdoll falls** for combat later, from its `engine/play/moves/ragdoll.blood`, because CMU has no death clips.
- **Cloth** for #76, from its `engine/physics/cloth`: clothes swing under their own weight and stay out of the body. Try this simulation on one character only, because it costs 3–6 ms per robe in every frame.
- **Walk check** as a test idea. Walk a character and measure how much the body tears or opens gaps at the joints, as its `testing/limbs` does.

## Credit

- Any copied code keeps the MIT notice and a link to its Bloodlathe source in the file header.
- Any moves we use get their licence credit in `CREDITS` and in the Credits section of `README.md`, next to the CMU credit.
- Bloodlathe uses Blood 0.0.25. Do not copy its code as is; port it to our Blood version (0.0.28 at the time of this decision) and write in English.
