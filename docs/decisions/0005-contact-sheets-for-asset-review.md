# 0005. Contact sheets for asset review

**Decided by:** Fredrik, 2026-12-29
**Updated by:** Fredrik, 2026-12-30, by assigning #25
**Issue:** #6, Contact sheets for asset review; #25, Fair review light and reference on contact sheets

## Decision

- The Contact sheet workflow stores each pull request's image on the `contact-sheets` branch and shows it in one pull request comment through the raw URL of that commit. Each new push updates the same comment.
- CI also uploads the contact sheet as a workflow artifact named `contact-sheet`. The job summary links to the run.
- The contact sheet script uses Chrome or Chromium, either on the CI runner or on the local computer, with software WebGL2.
- Review uses `light=neutral`, a neutral white light, in place of the former `day` preset. The neutral light applies only to review. An unknown light opens the normal game.
- Each asset shows one labelled extreme seed among its four seeds. The extreme seed is an existing seed at the edge of the asset's range of variation. Each sheet has a strip above the tiles with the mood board and the palette from `docs/vision.md`.

## Why

- The repository is public, so the `contact-sheets` branch gives the image a public place to show it directly on the pull request.
- Software WebGL2 gives the same image on every run. The script controls the browser through its built-in debugging interface, so the project needs no additional package dependencies.
- Neutral white light shows the asset's own colours and shapes. The extreme seed shows a wider range of variation, and the mood board gives a reference for comparison.
