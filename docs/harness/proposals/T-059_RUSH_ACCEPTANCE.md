# T-059 draft: Rush acceptance checklist (for Vig's review)

Status: **draft proposal**. Nothing is accepted. No Rush file changed. Data: `T-059_RUSH_ACCEPTANCE.json`.

## What this is
One machine-readable list of what Rush has to meet, where each requirement was approved, which
existing check proves it, and who may mark it accepted. It reuses what Rush already has (78 rule
tests, autoplay's PASS lines, render tests, 40 seeded campaigns, the fresh-eyes status) and the
state ladder already in `tools/review_inbox.py`. No new harness.

## Pinned commit
Rush `main` `5234059b00df89de56a8311ea54ad9805c88b5b8`. Its tree is identical to PR #62 head `09c6635`,
so the #62 fresh-eyes review and CI run #157 apply to the same code.

## Rules in the list
- Every criterion: stable id `RUSH-AC-nnn`, approved source (file + commit + section), evidence
  required, existing checks, evidence on record, status, acceptance (empty).
- Every criterion starts `unverified`. The author may move one to `built` only with exact-head CI
  it has actually read. `reviewer ACK`, `verdict` and `accepted` need a different agent; criteria
  marked for Duff need Duff.
- `author-run` and `ci-exact(unread)` evidence rows are leads, not acceptance.

## Evidence gathered for this draft (build evidence, author-run, not acceptance)
- `tools/test.sh` on `5234059`: `ALL PASS (78)`, `TESTS PASS`.
- `tools/autoplay.sh` on `5234059`: `AUTOPLAY PASS`, 114 PASS lines, 0 FAIL / SCRIPT ERROR.
- PR #62 review `FRESH-EYES REVIEW: PASS 09c6635` and status `success` on that sha.
- Not read: the CI run log on `09c6635` itself (taken from the reviewer's note), a phone install, the live itch channels.

## Summary of the 22 criteria
| Area | Ids | What blocks acceptance |
|---|---|---|
| Rules, screen, controls, saves, balance | 001-004, 006, 008, 011-013, 015 | Independent reviewer on exact-head CI |
| Rail readability, mobile | 005, 016 | T-034 / T-043 / T-049 on frozen #65-#67 |
| Events | 009 | 86 not built (T-028). Split into a/b/c |
| Art and sound | 010 | Duff decision |
| Week | 014 | Saturday rule A or B (Duff); Wed-Sat never played by a reviewer |
| Verdict and testers | 017, 018 | Duff only; are AI play reviews "testers"? |
| Gates and release | 019-022 | CI log read; reviewer-independence question; phone install; live channels |

## Decisions only Duff (or Vig, as noted) can make
1. Does the Dec 10 creative lock go into Rush `docs/DECISIONS.md`? Until it's recorded, RUSH-AC-101..107 have no citable source.
2. Two conflicts with `docs/PITCH.md`: premium $4.99-6.99 vs free, and "no 3D" vs eventual expressive 3D.
3. Saturday finale rule A or B.
4. Do AI play reviews count as testers for the kill criteria?
5. (Vig/Duff) Does a fresh Claude context count as an independent reviewer, or must it be another agent?

## Protected-rule boundary
Phase 1 (no protected change): the reviewed JSON goes into Rush as a doc plus a small validator run
by hand. Phase 2 (protected): running that validator in CI or in `nexus.py validate` touches
workflows and harness rules, so it waits for Duff before anyone builds it.

## Untouched
Frozen #63 `fe1daef`, #64 `a5a8d49`, #65 `98c3119`, #66 `9a28d16`, #67 `deabf23`, rule-lock PR #38. No lease taken.
