# 0004. Live Brenna client and release bundle

**Decided by:** Fredrik, 2026-12-29
**Issue:** #5, Connect Brenna to Tales Forge over Phoenix Channels and publish versioned web bundle

## Decision

- The same static web bundle runs on GitHub Pages and at `/3d/inn/`. `GET /3d/token` tells the client whether live talk with Brenna is available. The client uses the simulated offline talk otherwise.
- The bundle includes Phoenix 1.8.8 as a local ES module, so the client loads independently of a CDN.
- The client keeps a reviewer access code in tab storage (`sessionStorage`), which the browser clears when the tab closes.
- A `v*` tag publishes `tales-forge-3d-web.tar.gz` as a GitHub Release asset. `ex-tales-forge` downloads a pinned release in its Docker build. GitHub Pages continues to publish `main` as the quick preview.
