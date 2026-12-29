# 0001. Separate repo for the 3D spike

**Decided by:** Fredrik, 2026-12-29

## Decision

The 3D Valley Inn spike lives in its own private repo, `whyse-ab/tales-forge-3d`, not inside `whyse-ab/ex-tales-forge`.

## Why

- The Elixir CI and the rules for the text game stay untouched. Blood needs its own toolchain (Blood, LLVM `clang` and `wasm-ld`, Node), which would slow down and complicate the Elixir CI.
- The spike is throwaway-quality by design. A separate repo keeps experiments out of the text game.
- The repo stays private until Fredrik makes it public.
