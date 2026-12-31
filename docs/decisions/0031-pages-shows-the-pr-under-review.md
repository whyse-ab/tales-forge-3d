# Pages shows the PR under review

**Decided by:** Fredrik, 2026-12-31, by assigning #85
**Issue:** #85, CI: Pages shows the PR under review

## Decision

- Pages shows the build from the last push to a bobby/** branch or to main. The existing CI workflow deploys one site after build passes.
- The newest deploy cancels a deploy in progress.
- The HUD shows the short commit SHA. For a branch other than main, the HUD also shows PR N, or the branch name before the PR opens.
- After deploying a PR branch, CI sets the informational pages status on that commit with a link to the site.
- Pages serves all branches from one site. Copies for each PR would need a gh-pages branch.

## Supersedes

- Supersedes the decision in [0003](0003-publish-the-spike-to-github-pages.md) to publish only main.

## Why

- Reviewers see and measure a PR on Pages before the merge.
- The HUD identifies the code in each screenshot.
