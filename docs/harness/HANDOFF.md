# HANDOFF: studio harness (AI-nexus)

For any AI or person picking up the harness. Update this file in every PR here. Protocol: PROTOCOL.md.

## Bottleneck hooks — 2026-12-31

Duff asked for the studio's bottlenecks to be fixed with hooks attached (Dec 31, relayed by Torque). `tools/bottleneck_hooks.py` is read-only and has three: `current-builds` (itch page behind main), `vig-play-queue` (a head ready to play with no play verdict, Total Foxup first) and `owed-fixes` (hold with no new head, Torch #17 first). `studio/hooks.json` holds the kill switches, thresholds, approved releases and which commit each itch page runs.

- **Off means off.** A switched-off hook fetches nothing; with all of them off, `collect` makes no request.
- **Vig's queue** takes a head only with a formal `REVIEW: PASS` on that commit, signed by an AI that made none of the PR's commits, green CI, and a build artifact. Sign reviews and commits with `AI-Agent: <name>`; unsigned ones are listed as waiting.
- **Drift isn't a release OK.** A swap is named only from `approved_release`, and Duff's word is rechecked before use.
- **No schedule.** `.github/workflows/bottleneck_hooks.yml` runs by hand or when a PR changes the hooks. Hourly runs need Duff's own yes. Its log wakes nobody.

After every itch swap, add the page's new build id to the registry, or the hook flags it as unrecorded. The script can't swap a build, reach a reviewer's own app, or read the private board.

## No One Owns Tomorrow Chapter 1 registration — 2026-12-12

T-064 is registered against frozen #45, Build 79. On December 12 at 2:20 PM Central, Duff approved Medium effort for the existing NOOT Chapter 1 session only. Record the actual model and effort shown there, leaving any unverified variant unknown. The session must still verify private workspace and reviewer access, asset approvals and rights, and its own 4.8 editor and templates before taking a lease. Keep T-014 paused and T-023 separate.

## WRR three-zone registration — 2026-12-12

T-063 is proposed for the existing Sonnet session. Independent registration review is next. Once the registration lands, that session verifies private reviewer access and takes the exclusive lease. The base is duffquest #264; the #231 outdoor port has its own checkpoint. Torque’s successful-open receipt for the new runtime remains pending.

## Plugin-inspired improvement pilot — 2026-12-07

Duff approved logging IMP-006 through IMP-012 in IMPROVEMENTS.md and starting the advisory, read-only repeated-failure detector (T-048). No new queue, auto-retry, approval bypass, external service or data capture. Registration and independent review precede implementation; measure real results before expansion. T-047 remains independently gated.

## Studio checkpoint — 2026-11-30 22:18 UTC

Current operational snapshot; the older November 27 sections below are historical. This note does not modify task authority, leases, rules, or release gates.

- Rush: #53–55 merged; main b4153b7. Build 130 [#56](https://github.com/duffpowell-commits/Rush/pull/56) remains draft; exact-head CI green but independent review HOLD (missing main autoplay cross-prep assertion). AI playtester reported 8.5/10, S6 A+ 13/13, S7 A 16/16, no cross-prep observed through part of S8. Claude now owns consolidated follow-up after Codex workspace fetch problems; verify natural event coverage and UI regressions, preserve balance. Duff wants Rush live after gates; verify actual itch HTML5 and Android channels independently of CI. Prior public build 124 may be stale; current itch version unverified.
- Wash, Rinse, Regret: isolated full-day [#241](https://github.com/duffpowell-commits/duffquest/pull/241) head 775a5f6, build 1318, CI green; owner accepted improved walk and apron on S26 Ultra. Separate fresh-install test package, not legacy upgrade proof. Claude assigned interactive dishwashing preview next; retain day-loop/save parity and exactly-once completion. Branding #234 and original upgrade gates remain open; no public release.
- Lethemoor: live 216; [#84](https://github.com/duffpowell-commits/lethemoor/pull/84) build 218 visual-only harbor pass, 92 rules, 500-night parity, exact CI green, APK delivered; independent review and physical acceptance pending.
- Hunter: milestone 5 build 110 signed, [#39](https://github.com/duffpowell-commits/hunter/pull/39) merged; no new milestone.
- No One Owns Tomorrow: build 62, iPhone 11 Safari intro dismissal unresolved, Claude assigned UI-only investigation. Existing narrative presentation preview stays separate.
- Wildmade: parked. Icon-only tasks postponed by owner.
- Foxboard: free Blender oven proof imported into Godot (348 mobile triangles, 2652 detail triangles, animated door); no paid assets. PBR editor/GLB inspector follow-up pending; [#10](https://github.com/duffpowell-commits/Foxboard/pull/10) conflict resolution and mobile verification still needed. Complex character generation not yet replaced.
- Nexus: #11 and #12 merged; #11 records completed T-020 and fixes ledger fixture isolation. Do not treat the older empty-ledger statement as current; inspect actual ledgers. Review current task queue and leases before changing status; do not infer completed tasks from a prompt or stale branch.

### Workflow pain and next review
Repeated Codex workspace/network failures caused reconstructed local commits and lost downloads. Claude is assigned the current Rush and WRR work; avoid parallel duplicate implementations. Assess reliable continuation from exact upstream commits, incremental GitHub checkpoints, portable verified patches/artifacts when normal pushes are unavailable, and explicit distinction between local, remote, CI-tested, device-tested and live. Keep existing approval gates and truthful usage accounting; no new subscription or paid API calls. Assess Nexus app separately from the harness: prioritize evidence-based mobile workflow, project handoffs, and a reliable task dashboard. No changes to credentials, provider authorization, or deployment without explicit owner direction.

T-044 proposes a read-only Rush and WRR review inbox pilot. Claim after registration lands.

## Historical state (2026-11-27)
- On main: H1 foundation (T-001), the Nexus app rescue (T-018), the weekly studio audit (T-009), and the
  improvement loop from PR #10 (T-019): `docs/harness/IMPROVEMENTS.md`, `tools/improvement_report.py`,
  invoice-only `bench` cost, and `validate` type checks on outcome rows. 23 tests.
- Both ledgers are still empty, so every scorecard number is unknown. That's expected and isn't a pass.
- Studio focus: **Rush** (Duff, Nov 26: "Pause all of them we'll continue on rush"). The other games are paused in
  repos.json; their own docs don't say so yet (T-013).

## C1 Recoverable work (2026-11-30, T-024, PR #14, not merged)
Duff approved the scope by tap. New, optional until a separate PROTOCOL PR makes them required:
- `checkpoint T-xxx --agent A [--tests "OK"] [--level ci-exact --evidence URL]`: fetches, then records full SHAs
  (head, origin branch, merge-base with origin/main), pushed yes/no, dirty files, tests, verification level
  (`local` < `bundle` < `pushed` < `ci-exact` < `device` < `live`) as `checkpoints.jsonl` on `lock/T-xxx`.
  `checkpoints T-xxx` reads them from any fresh clone. Heartbeats keep them; release keeps a ref that has them.
- Push failing? `bundle T-xxx --agent A --out F` writes `F` + `F.json` (SHA-256, base, head). Works offline.
  Hand both files over; `resume F --repo <clone>` checks the hash, that the base is on origin and the exact head.
- Leases are per **session** now: a clone gets its own id (`.nexus/session`, or `--session`/`$NEXUS_SESSION`).
  A second session of the same agent is refused. To resume a dead workspace's live lease, pass its id (`locks` shows it).
- `handoff --task T-xxx` prints full SHAs, the base, a LOCAL ONLY warning and the last checkpoint.
- `claim` lists open PRs that mention the task (needs `gh`; says "skipped" otherwise).
- The remote branch is read straight from origin (`git ls-remote`), never from the local `origin/<branch>` copy:
  `verified` (origin has it), `missing` (deleted or never pushed), `cached` (origin unreachable; local copy shown),
  `none`. Only `verified` with remote = HEAD counts as pushed; `cached_remote_head` records the local copy.
  The base branch is fetched by explicit refspec, so a narrow fetch config can't leave it stale.

## Waiting on Duff
- T-016 Rush M1 verdict by Dec 1: play one service on the APK, then keep or park it (kill criteria in Rush docs/PITCH.md).
- `duff-ok` on T-002 (Rush rule lock) once its PR is open.
- Archive `nexus` + `Foxboard-forge` (T-008), separate GitHub identities per AI (T-010), chaos jam: unpause or cut before Dec 28 (T-014).

## Next steps, in order (updated 2026-11-30)
0. **Duff:** review and merge #14 (C1). Then a separate PROTOCOL PR (rule change, his OK) to make `--session`,
   `checkpoint` after each push and `bundle` on push failure required in sections 3-5.
   Claude: before starting T-021 (Rush) / T-022 (WRR) / T-023 (NOOT), `claim` it; one implementation each.
1. **Codex or ChatGPT: T-002 in Rush.** Copy the `duff-ok` label guard + `rule_lock` from godot-game-starter
   into duffpowell-commits/Rush on a new branch, open a PR to Rush `main`, and show the lock failing once on
   a test edit to a locked file before you call it working. No gameplay or art changes. Claim the lease first.
2. T-019 is stuck: no Sunday ChatGPT report is in the repo, and the Monday `studio-audit` cron has never fired
   (0 `schedule` events for any workflow, checked 2026-11-30; nothing in the workflow file explains it). A manual
   run was dispatched 2026-11-30 (see log). Duff decides: keep the Sunday ChatGPT report as T-019's exit, or
   accept the Actions audit + `improvement_report.py --as-of YYYY-MM-DDTHH:MM:SSZ` (full timestamp; a bare date crashes).
3. Log a usage row and an outcome row at the end of every task (T-015, PROTOCOL.md section 4).
4. Then T-003 (pre-push in duffquest + lethemoor) and T-013 (pause notes), each as its own PR.
5. Review follow-ups from #10 (not urgent): `usage report` still prints one USD total across sources; fold
   `improvement_report.py` into `bench --as-of`; give scorecard rows 2-7 a measurement method or drop them.

## Gotchas
- Lease refs live on this repo's remote as branches `lock/T-xxx`. Don't delete one you don't hold.
- `release` marks the lease released (a fast-forward commit), then tries to delete the ref. Claude cloud
  sessions' git proxy refuses ref deletes (HTTP 403), so released refs can stay; they count as free.
  Verified on GitHub 2026-11-26: claim, second claim refused, heartbeat, wrong-agent release refused,
  release, re-claim by another agent, release. `lock/T-001` was left behind by that test (released, harmless).
- `nexus.py` pushes lease refs with `--no-verify` (no code in them). The game repos' push guard is not involved.
- `studio_audit.py` skips private repos unless `--include-private`; never commit a report made with that flag.
- Game repos' Claude guard blocks force pushes; `takeover`/`release` use `--force-with-lease` on lease refs here only.

## Log (newest first)
- 2026-12-06 Codex proposed T-038 for wallet labels and isolated choice QA after #260 partial play.
- 2026-12-05 Codex proposed T-033 for the first isolated November morning after #259 validation.
- 2026-12-05 Codex proposed T-032 for the post-gala state mutation in duffquest #256. Claim after registration lands.
- 2026-12-05 Codex proposed T-029 for the two large-text layout findings on duffquest #254. Claim after registration lands.
- 2026-12-01 Claude (T-024, independent review comment on #14 at 77faad4): blocker fixed: `heartbeat` refused on a released lease (it used to extend expiry with `released` still true, hiding the task from `locks` while `claim`/`takeover` refused it). Nits: `bundle` now says why a checkpoint wasn't recorded (`not_recorded` in the manifest + CLI); `handoff` warnings use the verified origin SHA (LOCAL ONLY when GitHub is an ancestor of HEAD, NOT HEAD when diverged/behind), not @{upstream}. New tests: heartbeat-after-release (seen failing), claim/takeover after release keep checkpoints, resume idempotent, bundle reason (seen failing), narrow-fetch handoff (seen failing). `Ran 49 tests ... OK`, NEXUS VALID.
- 2026-12-01 Claude (T-024, ChatGPT's second #14 note): a successful fetch could still leave a stale origin/<branch> (remote deleted, no prune; or a narrow fetch config) and checkpoint called it pushed. Now the branch is checked with `git ls-remote` and the base is fetched by explicit refspec. Two regressions seen failing on the old code (`True is not false` x2), `Ran 44 tests ... OK`, NEXUS VALID.
- 2026-11-30 Claude (T-024, HOLD from ChatGPT's #14 review): a failed fetch let `checkpoint` count the cached origin/<branch> as pushed. Now `remote_status` verified|cached|none; pushed and higher need a fetch that succeeded just now; handoff says UNVERIFIED. Regression seen failing on the old code (`True is not false`), now passing. Merged main (#13) into #14, no conflicts; restored the `## Waiting on Duff` heading my first C1 edit dropped.
- 2026-11-30 Claude (T-024 C1, after Duff's scope tap): session-scoped leases, `checkpoint`/`checkpoints`, `bundle`/`resume`, handoff with full SHAs + LOCAL ONLY + last checkpoint, open-PR warning on claim; fixed handoff cutting the first letter off modified file names. 18 new tests seen failing on the old nexus.py (17 errors + 1 failure), now `Ran 41 tests ... OK`, `NEXUS VALID`; mutation checks (session check off, pushed check off) each fail tests. Real GitHub: claim T-024, checkpoint `pushed` 32f8355d7ae9c7130c5242aa9d47804201a212ce, heartbeat from session `someone-else` refused; bundle of an unpushed scratch commit 68fa2c6025690504e27e54499490851fe5ae1d66 (sha256 d9b680d6...f30d84c), clone deleted, fresh clone `checkpoints` listed both rows, `resume` rebuilt the exact head. studio-audit manual run https://github.com/duffpowell-commits/AI-nexus/actions/runs/46528087863 success; the cron still has 0 scheduled runs. Not merged: waits on Duff (AGENTS.md rule 7). Lease T-024 kept until merge.
- 2026-11-30 Claude (review only, no code/rule/lease changes): `docs/harness/REVIEW_2026-11-30.md`. Re-ran 23 harness tests OK, NEXUS VALID, app 19 tests + build + smoke green on main 299f7cc. Found: active Rush/WRR/NOOT work has no task ids or leases; leases are per agent not per session (second `claude` session could heartbeat the first's lease); handoff has no full SHAs or verification level; studio-audit cron has 0 scheduled runs so T-019 can't close. Recommends milestone C1 Recoverable work (checkpoint, bundle/resume, session leases); waits on Duff's scope OK.
- 2026-11-27 Claude (independent review of #10, T-019): harness + Nexus CI green on head 8d46dc2; 21 tests OK and NEXUS VALID re-run here. Mutation-tested the 4 new tests: they catch window edges, the n>=3 rule, unknown blockers and source mixing, but not abandoned/reverted counted as passes (test added). Fixed two measurement bugs the loop depends on: `bench` usd_per_pass summed estimates with invoices (now invoice-only, so it stays `-` until invoice rows exist), and `validate` let hand-written outcome rows through with a bad `result`, string `ci_first_try` or negative `review_blockers` (now rejected). 23 tests OK. Follow-ups, not blockers: `usage report` still prints one USD total across sources; improvement_report.py repeats bench logic (fold into `bench --as-of` later); scorecard rows 2-7 have no automated measure yet. Merge waits on Duff's OK (AGENTS.md rule 7).
- 2026-11-27 ChatGPT: T-019, branch `chatgpt/harness-improvement-loop`. Added IMPROVEMENTS.md, read-only weekly scorecard and four focused unit tests (all passed locally); the 17 existing harness tests also passed, 21 total `OK`, and `nexus.py validate` printed `NEXUS VALID` against the fetched branch files. Both ledger files were comment-only: performance baseline unknown. Next: independent Claude review, full harness CI, Duff's merge approval if required; keep Rush as studio focus. Sunday ChatGPT audit is scheduled separately, recommendation-only. No game changes or live provider calls.
- 2026-11-26 23:25 UTC Claude: #6 and #7 merged on Duff's OK; harness + Nexus CI green on main; first studio-audit run succeeded (all public repos cloned). T-001, T-009, T-018 marked done.
- 2026-11-26 Claude: audit of all studio repos + H1 foundation branch (this file).

### Rush and WRR review inbox pilot (T-044)

Run `python3 tools/review_inbox.py TASK FULL_CURRENT_PR_SHA` from the Nexus checkout. Obtain the current head from the PR on each run. The command reads the registered task and a single lease-ref snapshot, including checkpoints retained after release. It reports one next action. A later observed SHA requires its own verified build checkpoint. This projection has no permission to claim, approve, publish or change task status.

The optional append-only review receipts in `ledger/review_receipts.jsonl` reference public evidence. Enter a receipt only after checking the source and actor. Each row has a stable id, task, full head, artifact_sha256 (64 hex digits), UTC ts, actor, kind and public repository evidence URL. Use a distinct source receipt for artifact verification, reviewer ACK, reviewer verdict (result PASS/FAIL/HOLD), or explicit acceptance by Duff. A blocked receipt adds reason. An owner resolution adds resolves (the blocked receipt ID). Record event times in UTC; distinct IDs break timestamp ties. Local inspection can substitute a JSONL file with --receipts. Empty evidence leaves progress unverified. The CLI reconciles supplied metadata offline after reading the Nexus snapshot; it does not authenticate attestations or download artifacts. Keep private links and chat outside this ledger.

Receipts must be timestamped at or after the latest exact build checkpoint. Actor names must be nonblank strings without surrounding whitespace. Artifact digests must be exactly 64 lowercase hexadecimal characters. The CLI cannot verify receipt attribution. The accepted state records explicit owner acceptance of the candidate and grants no release authority.

- 2026-12-07 Codex proposed T-045 for starter-only build permissions. Claim after registration reaches main and ownership is free.

- 2026-12-07 Codex proposed T-047 for offline, task-scoped recall using the Rush/WRR review inbox. T-041 covers Home decision-card attribution. T-047 consumes existing evidence and preserves its attribution limits. Claim only after registration reaches main and ownership is free.

### Offline Rush/WRR context (T-047)

From a local Nexus checkout, run the following with independent full commit pins and a UTC snapshot time. PROJECT is Rush or duffquest. Use reviewed public clones or synthetic fixtures only. The configured origin is a project-selection check; provenance of the supplied clones, commits and snapshot time remains the caller's responsibility.

    python3 tools/offline_context.py PROJECT TASK CANDIDATE_SHA --project-dir GAME_CLONE --nexus-dir NEXUS_CLONE --nexus-rev REGISTRY_SHA --lock-rev TASK_LOCK_SHA --as-of YYYY-MM-DDTHH:MM:SSZ

The reader uses local Git blobs. A missing lock pin leaves review evidence unknown. The supplied snapshots describe the selected observation; a date alone cannot reconstruct earlier lease history. The reader lists rule references, labels registry criteria, and uses T-044 reconciliation for exact-head evidence. Review attestations still require external verification. The packet fits 4096 UTF-8 bytes; essential evidence overflow produces a bounded error and a nonzero exit.

For machine-readable decisions, the supported input is a line in the pinned project's docs/DECISIONS.md beginning with `NEXUS-DECISION ` followed by a JSON object. Fields are repo, task, topic, id, value and UTC ts, with optional supersedes (an earlier ID in the same group) and expires (UTC). For example, a synthetic row is:

    NEXUS-DECISION {"repo":"Rush","task":"T-example","topic":"tile","id":"b","value":"teal","ts":"2026-12-02T00:00:00Z","supersedes":"a"}

Existing prose-only decisions remain unknown to this reader. It does not modify source records. Conflicting decisions cite their lines for inspection. Superseded values stay historical even if their replacements expire. The output states are observations only.

### T-048 advisory repeat-failure pilot

Run `python3 tools/repeat_failures.py T-043 FULL_SHA --as-of YYYY-MM-DDTHH:MM:SSZ --receipts REVIEWED_JSONL`
from Nexus. The input is an explicitly reviewed local projection of existing public receipts or synthetic fixtures,
not a new ledger. An ordinary blocked receipt without an explicit unique attempt ID, operation, reason and outcome
is unknown. Accepted operation names are approval_delivery, artifact_delivery, review_delivery and build_verification.
The controlled failure reasons are timeout, permission, unavailable, missing_evidence or other. Outcomes are
expired, denied, pending, failed, progress and accepted. A reported material change only resets the same operation
when the caller has independently verified it and sets verified_change=true; the CLI does not authenticate it.
The input id, attempt_id, task, full head, UTC ts and public GitHub evidence link are required. Duplicate receipt
or attempt IDs do not count twice; conflicting IDs fail closed. Two distinct unchanged expired/failed attempts
create one incident; denial/pending outcomes remain separate. A different candidate head is not a repeat.
The JSON output is bounded to 4096 bytes, advisory only, and never retries, approves, or suppresses required approval.
Synthetic paired timeout and productive-repair tests do not establish real savings. Report missing records as unknown;
compare actual observed attempts, accepted outcomes and owner interventions before expanding the pilot.

- 2026-12-07 Codex proposed T-051 for the fryer DRAIN thermostat observed in Torque review 005. T-040 covered phase headings. Claim after registration lands and ownership is free.
