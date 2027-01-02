# Pages shows the PR under review

**Decided by:** Fredrik, 2026-12-31, by assigning #85
**Issue:** #85, CI: Pages shows the PR under review
**Updated:** Fredrik, 2026-12-31, by assigning #89: any branch deploys, not only bobby/**

## Decision

- Pages shows the build from the last push to any branch, main included. Any branch may deploy, so a PR branch with any name reaches Pages. The existing CI workflow deploys one site after build passes.
- The newest deploy cancels a deploy in progress.
- The HUD shows the short commit SHA. For a branch other than main, the HUD also shows PR N, or the branch name before the PR opens.
- After deploying a PR branch, CI sets the informational pages status on that commit with a link to the site.
- Pages serves all branches from one site. Copies for each PR would need a gh-pages branch.
- A push that changes only files under `docs/` does not deploy Pages.

## Supersedes

- Supersedes the decision in [0003](0003-publish-the-spike-to-github-pages.md) to publish only main.

## Why

- Reviewers see and measure a PR on Pages before the merge.
- Any branch may deploy. The last push wins, and the HUD label says what is live, so a stray branch is not mistaken for main.
- The HUD identifies the code in each screenshot.
