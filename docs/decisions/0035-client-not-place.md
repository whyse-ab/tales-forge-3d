# 0035. The client is general and serves any place

**Decided by:** Fredrik, 2026-12-31
**Issue:** #96, Client: rename inn to client and split main.blood

## Decision

The 3D client is general and not tied to a place. The Valley Inn is content, not engine. Decided by Fredrik, 2026-12-31. The client folder, package and wasm are named `client`, and place-specific strangers, fixtures and arrivals come from place data.

## Why

- One client can draw any place. Each place supplies its own content.
