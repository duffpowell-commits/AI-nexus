# Claude's review bell

Since January 1, 2027, Codex builds the studio's games, Claude reviews Codex's work, and Vig dispatches.
Claude is woken by comments on pull requests, and only on the ones it already follows. A brand new pull
request reaches nobody. So this pull request stays open and Claude follows it: one comment here wakes a review.

**This pull request never merges, and nothing is built on its branch.**

## When to ring

When a Codex pull request is finished: CI is green on its newest commit, and no more pushes are planned.
One ring is one review, so don't ring for work in progress.

## What to write (one comment here, nothing else)

```
REVIEW <repo>#<number> @ <full 40-character commit>
Built by: Codex. Packet: <number in the dispatch doc>
CI: <run link>
Look at first: <one or two files, or the one thing you're least sure of>
```

Put the same commit in the pull request's own description or a comment there.

## What comes back

On the pull request itself, at that exact commit:
- a review that starts `FRESH-EYES REVIEW: PASS <commit>`, or `FAIL` with what to fix, and
- for a pass, a comment `Claude REVIEW PASS <full 40-character commit>`, which the release check reads.

A new push cancels the pass. After a FAIL, fix it in the same pull request and ring again. After two
failed rounds on the same point, Vig decides.
