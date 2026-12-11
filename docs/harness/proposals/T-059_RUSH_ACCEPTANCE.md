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
| Week | 014 | Rule A not built/checked; Wed-Sat never played by a reviewer |
| Verdict and testers | 017, 018 | Duff's verdict; no human tester data yet |
| Gates and release | 019-022 | CI log read; phone install; live channels |

## Decisions (answered)
Duff confirmed Vig's five answers on Dec 11 ("Yes, all five"):
1. Record the Dec 10 creative lock in Rush's decisions log. Proposed text: `T-059_DECISIONS_ENTRY.md`.
2. Free and 2D first, expressive 3D later, supersede the pitch's premium price and "no 3D".
3. Saturday finale: rule A.
4. Only real people count as kill-criteria testers; AI sessions are QA.
5. A fresh Claude context counts as independent code review, never as play or phone acceptance.

## Evidence matrix (generated from the JSON)
Levels: `author-run` = Claude ran it (not acceptance); `ci-exact(unread)` = CI on the same tree, log not read by Claude; `reviewer` / `reviewer-play` = someone other than the author.

| ID | Requirement | Reuses | On record (level) | Status | Blocker |
|---|---|---|---|---|---|
| 001 | Tickets carry clocks; one turn is one minute of service; tables walk when the cl | tests/run_tests.gd: test_kitchen_fire_to_table, test_kitchen_walks_and_stress, test_walkou | author-run, ci-exact(unread) | unverified | — |
| 002 | Stations plus PASS; stations open by service (grill+fry S1, saute S2, cold S3). | test_kitchen_stations_open; autoplay STATIONS PASS | author-run, ci-exact(unread) | unverified | — |
| 003 | Each cook has 3 actions a turn (crew_ap default 3); invalid actions spend nothin | test_invalid_actions_never_spend; test_own_station_tap_feedback_spends_nothing; autoplay Z | author-run, ci-exact(unread) | unverified | — |
| 004 | Burns, stress and walkouts: a burnt pan refires, stress past the cap makes a coo | test_kitchen_burn_refires; test_quit_warning_matches_end_turn; test_second_wind_and_ramp;  | author-run, ci-exact(unread) | unverified | see notes |
| 005 | The rail shows what is coming next (next 3) readably. | guidance_render.gd; autoplay RAIL PAGE PASS | author-run | unverified | see notes |
| 006 | Playable screen: rail, line, crew, FIRE / PLATE / RUN (plus PREP, RUSH), END TUR | autoplay TAP PASS, PLAY PASS, FLOW PASS, WINDOW PASS | author-run, ci-exact(unread) | unverified | — |
| 007 | First minute teaches a new player (guided Monday, coach hints, KEY card). | test_guided_opening; test_coach_hints_short; autoplay COACH PASS, GUIDE PASS | author-run, ci-exact(unread) | unverified | — |
| 008 | End-of-service grade screen whose points add up. | test_kitchen_grade; autoplay GRADE PASS, GRADE FIT PASS; tests/build145_polish.gd | author-run, ci-exact(unread), reviewer-play | unverified | see notes |
| 009 | Service events: a 12-top push, an 86, a refire call-out. | test_kitchen_events (PARTY OF 12); test_kitchen_burn_refires (REFIRE call-out) | author-run, ci-exact(unread) | unverified | see notes |
| 010 | Real art and sound for one service. | autoplay SOUND PASS, MUSIC PASS, INK PASS | none | unverified | Duff: does the current sprite set count as 'real art' for M1 |
| 011 | Tap a cook to select, tap a reachable station to walk, the action button acts; r | tests/mobile_touch.gd; tests/four_service_inputs.gd; test_tap_command; autoplay TAP COMMAN | author-run, ci-exact(unread) | unverified | — |
| 012 | A drag previews destination and cost; invalid release, cancel, resize, pause and | test_drag_command; autoplay DRAG COMMAND PASS, CANCEL PASS, INTERRUPT PASS | author-run, ci-exact(unread) | unverified | — |
| 013 | A save resumes the same minute; older save versions migrate. | test_kitchen_save_resumes_same_service; test_save_migrates_v1/v2; test_v9_active_run_migra | author-run, ci-exact(unread) | unverified | — |
| 014 | Mon-Sat week; Saturday finale uses rule A (rotating, meaningful Saturday challen | test_saturday_win_goes_endless; test_week_grade_and_stars; tests/week_render.gd; autoplay  | author-run, ci-exact(unread) | unverified | see notes |
| 015 | Difficulty stays inside approved bounds: service 2 bot loss at or under 55%, and | test_kitchen_service_curve; test_kitchen_progression_balance; CI campaign/benchmark diff s | author-run, ci-exact(unread) | unverified | — |
| 016 | Readable and usable at 360 and 390 px, Large/Huge text and High Contrast, Settin | tests/*_render.gd; tests/build145_polish.gd; test_touch_targets | author-run, ci-exact(unread) | unverified | see notes |
| 017 | Duff's keep-or-park verdict after playing one service on his phone. | — | none | unverified | Only Duff. T-016 is still todo. |
| 018 | Of 5 human testers, at least 2 start a second service unasked; fun at least 6/10 | — | none | unverified | see notes |
| 019 | Exact-head CI green: ALL PASS, AUTOPLAY PASS and the repo's render/benchmark ste | build.yml test + android jobs | ci-exact(unread) | unverified | — |
| 020 | Fresh-eyes PASS from a reviewer with a fresh context on the exact head. | fresh_eyes.yml | reviewer | unverified | see notes |
| 021 | Signed APK installs and updates over the previous build on Duff's phone; launche | CI apksigner verify step | none | unverified | see notes |
| 022 | itch HTML5 and Android channels serve the exact build, checked directly (not inf | butler push step | none | unverified | — |

## Protected-rule boundary
Phase 1 (no protected change): the reviewed JSON goes into Rush as a doc plus a small validator run
by hand. Phase 2 (protected): running that validator in CI or in `nexus.py validate` touches
workflows and harness rules, so it waits for Duff before anyone builds it.

## Untouched
Frozen #63 `fe1daef`, #64 `a5a8d49`, #65 `98c3119`, #66 `9a28d16`, #67 `deabf23`, rule-lock PR #38. No lease taken.
