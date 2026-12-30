# 0017. Hearth, candle and exterior dusk lighting

**Decided by:** Fredrik, 2026-12-30, by assigning #36
**Issue:** #36, Look: hearth light falloff, dark corners and cool dusk edge

## Decision

- The hearth light falls off steeply, and the dusk ambient light drops toward Night blue. The player keeps a minimum light so the player stays readable in dark corners.
- Cool Dusk blue light comes from the outer walls and the outer doorways and fades inward.
- The fragment shader lights up to eight candles from one fixed uniform array. The tables draw one candle each, and each bar draws two. Drawing and lighting take the candle spots from `rules/candle_lights.blood`.
- Neutral review light stays as decision 0005 describes.

## Why

- The grid decides where things are (decision 0013). The current grid has outer walls and doorways, and the dusk light uses those.
- The Valley Inn has seven candles. Eight gives every one of them a light pool in a single render pass.
