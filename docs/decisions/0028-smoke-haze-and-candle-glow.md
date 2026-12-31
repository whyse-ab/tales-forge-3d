# 0028. Smoke haze and candle glow

**Decided by:** Bobby, 2026-12-31, when building #58, which Fredrik assigned
**Issue:** #58, Look: smoke haze and glow around fire and candles

## Decision

- The surface shader mixes a soft, pale haze of Smoke `#8c8178` and Snow `#dce3ea` into the upper air of the inn. The veil is thicker under the cross beams from `rules/roof_beams.blood`. Its opacity stays at or below 0.36. The hearth, its chimney and the roof timbers keep their original dark tones.
- The alpha channel remains the glow mask. Alpha below 1 marks the hearth flame and the brightest embers. Alpha above 1 marks candle flames. Walls and other lit surfaces keep alpha 1.
- Only the flame of each candle has the candle flame material. The existing glow pass blurs both sources. It colours the fire glow with Hearth `#f2a541` and Ember `#c4622a`, and keeps the candle light separate in the blur alpha to give each candle a small Hearth `#f2a541` halo. Each candle also warms the tabletop and the nearest mugs.
- Neutral review light shows the scene with even light, and dusk alone adds haze, glow and the red hearth reflection on the floor.
- The haze uses the same clock as the fire, so `?freeze=1` keeps both still.

## Why

- Separate encodings in one channel add candles to the existing glow pass and keep the same number of render targets.
- The mask comes from the light sources themselves, so a bright lit wall stays free of glow.
- The shared surface shader gives the haze the same depth and sight cuts as the surfaces behind it, with no additional draw call.
