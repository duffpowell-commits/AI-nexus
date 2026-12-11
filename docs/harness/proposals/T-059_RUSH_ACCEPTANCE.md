# T-059 draft: Rush acceptance checklist (round 3, for Vig's review)

Status: **draft proposal**. Nothing is accepted and nothing is enforced in CI. No Rush file changed. Data: `T-059_RUSH_ACCEPTANCE.json` (this file is generated from it).

## What changed in round 3 (Vig's round-2 review 6302018554: proposal PASS with two refinements)

- RUSH-AC-108 (future expressive 3D) is now **deferred-direction**: later direction, not a current release requirement.
- RUSH-AC-111 (dry line-cook humor) is now **implemented-unverified**: humor quality is unchecked, not absent; a voice pass would be a new requirement only if Duff scopes one.
- Main merged again (keeps T-061). Made on Duff's pick "Fix then merge" (2026-12-11 16:31 UTC).

## What changed in round 2 (Vig's HOLD, PR #56 review 6301765427)

1. Merged current `main` into this branch; the T-060 entry is kept, T-059 sits before it.
2. Every criterion now has a class: **approved-not-implemented** (status NOT IMPLEMENTED), **implemented-unverified** (on main, no independent evidence on that head), **legacy-regression** (reviewed on an unmerged frozen head; a baseline, never acceptance of main), **acceptance-gate** or **deferred-direction** (later direction, not a release requirement now).
3. Five gates are kept apart on every criterion: builder tests, independent code review, actual play, physical device, release. Each gate shows its status on main `5234059` and, separately, historical rows with their own full commits.
4. The reviewed candidates #63-#67 are reconciled as RUSH-AC-201..204 with each verdict, reviewer, time and link, and none counts as current-head acceptance.
5. The round-1 line that Duff confirmed five answers on Dec 11 is removed as a source; no record of it was found. Those five items are now proposed decisions P1-P5. Only decisions on record (D-1..D-5) are cited.
6. Legacy behaviors that the Dec 10 lock supersedes (S1-S6) are listed so no test locks them in (Vig, board 2026-12-11 15:06 UTC).

Round 2 was made by the Duet thread on Duff's pick ("Fix it here", 2026-12-11 15:51 UTC). Round 1 was by another Claude session.

## Pinned commit
Rush `main` `5234059b00df89de56a8311ea54ad9805c88b5b8` (main = dev release build 158. Same git tree (988eefd8) as PR #62 head 09c6635052c024fed89843f3c6898a5096fe61d6.)

## Counts

39 criteria: 19 implemented-unverified, 9 approved-not-implemented, 6 acceptance-gate, 1 deferred-direction, 4 legacy-regression. Status: 25 UNVERIFIED, 9 NOT IMPLEMENTED, 1 DEFERRED (later direction; not a current release requirement), 4 UNVERIFIED on main. Accepted: 0.

## Decisions on record (cited as sources)

- **D-1** Rush director creative lock: Nexus board (private): RUSH DIRECTOR CREATIVE LOCK, 2026-12-10 08:05 UTC, owner-approved per that entry (Duff via Vig)
- **D-2** 86 It as a bounded optional special-service prototype after the station correction clears its gates: Nexus board (private): OWNER APPROVAL RUSH-86-001, 2026-12-05 08:17 UTC
- **D-3** Rotating equipment store, station specialization, non-power cosmetic rewards: Nexus board (private): OWNER APPROVAL RUSH-SHOP-001, 2026-12-05 08:19 UTC
- **D-4** Week stars (C) and week grade (D) built; Saturday rule A/B left open: docs/WEEK_FINALE_PROPOSAL.md @ `5234059`, Duff, Dec 1: 'Do d and c like you suggested.'
- **D-5** Fresh-eyes gate: a fresh-context reviewer's 'FRESH-EYES REVIEW: PASS' on the exact head: docs/FRESH_EYES.md @ `5234059`, whole file

## Proposed decisions (not on record, not treated as approved)

- **P1** Record the Dec 10 lock in Rush docs/DECISIONS.md (text: T-059_DECISIONS_ENTRY.md) (proposed)
- **P2** Rewrite docs/PITCH.md price and 3D lines to match the lock (the lock itself is on record; the doc edit is proposed) (proposed)
- **P3** Saturday finale rule A (proposed: not on record)
- **P4** Only real people count as kill-criteria testers; AI play is QA evidence (proposed: not on record)
- **P5** A fresh-context Claude review counts as independent code review and never as play or phone acceptance (proposed: not on record)
- **P6** Vig's human playtest protocol for RUSH-AC-018 (board 2026-12-11 15:06 UTC) (proposed by Vig)

## Superseded legacy behaviors (not regression criteria)

Historical behaviors, not bugs against their old spec (Vig, board 2026-12-11 15:06 UTC, line refs on #67 deabf23; re-located on main by the round-2 editor). They are NOT regression criteria: no test may lock them in.

- **S1** A house cook is marked gone only if another house cook remains; the last one always returns next service. `scripts/game.gd ~L838-845 @ 5234059b00df89de56a8311ea54ad9805c88b5b8`. Superseded by RUSH-AC-102.
- **S2** RETRY brings walked-out cooks back. `scripts/game.gd retry_service ~L3314 @ 5234059b00df89de56a8311ea54ad9805c88b5b8`. Superseded by RUSH-AC-102.
- **S3** NEW WEEK clears the save (no campaign carry-over). `scripts/game.gd ~L1007 @ 5234059b00df89de56a8311ea54ad9805c88b5b8`. Superseded by RUSH-AC-103.
- **S4** A served Saturday switches the run to endless (KEEP COOKING). `scripts/game.gd ~L893-895 @ 5234059b00df89de56a8311ea54ad9805c88b5b8`. Superseded by RUSH-AC-103 / RUSH-AC-106.
- **S5** Only DEV, MO and JO gain persistent XP. `scripts/game.gd ~L868-870 @ 5234059b00df89de56a8311ea54ad9805c88b5b8`. Superseded by RUSH-AC-103 / RUSH-AC-104.
- **S6** Premium price; 3D listed as not in this game. `docs/PITCH.md L26, L31 @ 5234059b00df89de56a8311ea54ad9805c88b5b8`. Superseded by RUSH-AC-107 / RUSH-AC-108.

## Evidence matrix (status per gate on main 5234059; "hist." = historical rows on other heads)

| ID | Class | Requirement | Builder | Code review | Play | Device | Release | Status |
|---|---|---|---|---|---|---|---|---|
| 001 | implemented-unverified | Tickets carry clocks; one turn is one minute of service; tables walk when the clock run... | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 002 | implemented-unverified | Stations plus PASS; stations open by service (grill+fry S1, saute S2, cold S3). | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 003 | implemented-unverified | Each cook has 3 actions a turn (crew_ap default 3); invalid actions spend nothing. | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 004 | implemented-unverified | Burns refire and stress is previewed: a burnt pan refires; END TURN warns before a cook... | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 005 | implemented-unverified | The rail shows what is coming next (next 3) readably. | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 006 | implemented-unverified | Playable screen: rail, line, crew, FIRE / PLATE / RUN (plus PREP, RUSH), END TURN. | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 007 | implemented-unverified | First minute teaches a new player (guided Monday, coach hints, KEY card). | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 008 | implemented-unverified | End-of-service grade screen whose points add up. | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 009a | implemented-unverified | PARTY OF 12 (big table) event lands mid-service and is telegraphed. | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 009b | approved-not-implemented | 86 It: optional ingredient-shortage special service; both choices and consequences show... | not built | not built | not built | not built | not built | NOT IMPLEMENTED |
| 009c | implemented-unverified | Refire call-out after a burn. | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 010 | implemented-unverified | Real art and sound for one service. | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 011 | implemented-unverified | Tap a cook to select, tap a reachable station to walk, the action button acts; repeated... | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 012 | implemented-unverified | A drag previews destination and cost; invalid release, cancel, resize, pause and focus ... | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 013 | implemented-unverified | A save resumes the same minute; older save versions migrate. | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 014 | implemented-unverified | Mon-Sat week frame: day strip, SATURDAY FINALE card, week grade and 1-3 stars on the vi... | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 015 | implemented-unverified | Difficulty stays inside approved bounds: service 2 bot loss at or under 55%, and the 40... | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 016 | implemented-unverified | Readable and usable at 360 and 390 px, Large/Huge text and High Contrast, Settings incl... | builder pass | none (+1 hist.) | none | none | none | UNVERIFIED |
| 017 | acceptance-gate | Duff's keep-or-park verdict after playing one service on his phone. | n/a | n/a | none | none | n/a | UNVERIFIED |
| 018 | acceptance-gate | Of 5 human testers, at least 2 start a second service unasked; fun at least 6/10 after ... | n/a | n/a | none | none | n/a | UNVERIFIED |
| 019 | acceptance-gate | Exact-head CI green: ALL PASS, AUTOPLAY PASS and the repo's render/benchmark steps. | builder pass | n/a | n/a | n/a | n/a | UNVERIFIED |
| 020 | acceptance-gate | Fresh-eyes PASS from a reviewer with a fresh context on the exact head. | n/a | none (+1 hist.) | n/a | n/a | n/a | UNVERIFIED |
| 021 | acceptance-gate | Signed APK installs and updates over the previous build on Duff's phone; launcher icon ... | n/a | n/a | n/a | none | n/a | UNVERIFIED |
| 022 | acceptance-gate | itch HTML5 and Android channels serve the exact build, checked directly (not inferred f... | n/a | n/a | n/a | n/a | none | UNVERIFIED |
| 101 | approved-not-implemented | Roster cap of three active cooks, enforced as a rule across hire, retry, load and app k... | not built | not built | not built | not built | not built | NOT IMPLEMENTED |
| 102 | approved-not-implemented | A cook who quits is gone for the rest of that campaign; RETRY, CONTINUE and a new week ... | not built | not built | not built | not built | not built | NOT IMPLEMENTED |
| 103 | approved-not-implemented | Surviving cooks keep their identity and progression across weeks; personalities and spe... | not built | not built | not built | not built | not built | NOT IMPLEMENTED |
| 104 | approved-not-implemented | Under the cap, the shop always offers one random new cook with a distinct personality a... | not built | not built | not built | not built | not built | NOT IMPLEMENTED |
| 105 | approved-not-implemented | Escalation through orders/events and fatigue/ingredient shortages that stays achievable... | not built | not built | not built | not built | not built | NOT IMPLEMENTED |
| 106 | approved-not-implemented | Saturday is a memorable, rotating finale. | not built | not built | not built | not built | not built | NOT IMPLEMENTED |
| 107 | implemented-unverified | Free to build an audience; no ads and no payment timers. | none | none | n/a | n/a | none | UNVERIFIED |
| 108 | deferred-direction | 2D stays the production foundation now; an expressive 3D kitchen later, keeping turn-ba... | n/a | n/a | n/a | n/a | n/a | DEFERRED (later direction; not a current release requirement) |
| 109 | approved-not-implemented | Rotating equipment store (deterministic, week-seeded, nonessential offers; essentials p... | not built | not built | not built | not built | not built | NOT IMPLEMENTED |
| 110 | approved-not-implemented | Cosmetic rewards for completed weeks give no power and stay separate from permanent cre... | not built | not built | not built | not built | not built | NOT IMPLEMENTED |
| 111 | implemented-unverified | Authentically dry line-cook humor in kitchen language, second to tactics. | n/a | n/a | none | n/a | n/a | UNVERIFIED |
| 201 | legacy-regression | Station assignment readability: current station solid, pending walk dashed until arriva... | not on main (+1 hist.) | not on main (+1 hist.) | not on main (+3 hist.) | none | n/a (draft candidate, not published) | UNVERIFIED on main (not merged); historical verdict: scoped PASS |
| 202 | legacy-regression | All three NEXT arrivals keep dish/BIG identity and times; the full PACE row shows when ... | not on main (+1 hist.) | not on main (+1 hist.) | not on main (+2 hist.) | none | n/a (draft candidate, not published) | UNVERIFIED on main (not merged); historical verdict: scoped PASS |
| 203 | legacy-regression | The activated Settings row stays under the same tap across text-size and contrast rebui... | not on main (+1 hist.) | not on main (+1 hist.) | not on main (+2 hist.) | none | n/a (draft candidate, not published) | UNVERIFIED on main (not merged); historical verdict: FAIL |
| 204 | legacy-regression | Settings list scrolls by touch drag and keyboard (PageDown/End) at 360 and 390, includi... | not on main (+1 hist.) | not on main (+1 hist.) | not on main (+2 hist.) | none | n/a (draft candidate, not published) | UNVERIFIED on main (not merged); historical verdict: scoped PASS |

## Reviewed candidates (legacy-regression rows)

### RUSH-AC-201: T-027 done_when (registered scope)
Station assignment readability: current station solid, pending walk dashed until arrival; initials and FIRE/RUN/DONE readable; turn cost, timing, economy and saves unchanged.

- Builder: `a5a8d49ad8ad0715356aaad9798470f14edbd754` builder CI test/android/gate success; ci, time n/a; https://github.com/duffpowell-commits/Rush/actions/runs/47563711123. conclusions read via API Dec 11
- Code review: `a5a8d49ad8ad0715356aaad9798470f14edbd754` PASS (code, no play); Blitzo, 2026-12-05T20:40:14Z; https://github.com/duffpowell-commits/Rush/pull/64#issuecomment-7445010741
- Play: `a5a8d49ad8ad0715356aaad9798470f14edbd754` PASS: Monday + Tuesday full, 390x844, Large + High Contrast; Wednesday not played; Torque, 2026-12-06T05:06:26Z; https://github.com/duffpowell-commits/Rush/pull/64#issuecomment-7452013587
- Play: `a5a8d49ad8ad0715356aaad9798470f14edbd754` PARTIAL (interim); Torque, 2026-12-05T22:55:26Z; https://github.com/duffpowell-commits/Rush/pull/64#issuecomment-7447163213
- Play: `fe1daef75548d67b4b60e76fda21aa29664242e0` 8/10 partial play, desktop window (not 390), not accepted; Blitzo, 2026-12-04T21:47:24Z; https://github.com/duffpowell-commits/Rush/pull/63#issuecomment-7425142435. #63 is the parent change carried inside #64
- Note: #63 fe1daef is contained in #64. The historical verdicts listed for this criterion are regression baselines on their own heads and never count as acceptance of main or of a later head.

### RUSH-AC-202: T-034 done_when (registered scope)
All three NEXT arrivals keep dish/BIG identity and times; the full PACE row shows when Settings opens; 360 and 390, normal/large, with/without high contrast.

- Builder: `98c311966786bfdb86709bb4dbb0168a04870ec8` builder CI test/android/gate success; ci, time n/a; https://github.com/duffpowell-commits/Rush/actions/runs/47580229739. conclusions read via API Dec 11
- Code review: `98c311966786bfdb86709bb4dbb0168a04870ec8` PASS with notes (code, no play); Blitzo, 2026-12-05T23:37:12Z; https://github.com/duffpowell-commits/Rush/pull/65#issuecomment-7447712539
- Play: `98c311966786bfdb86709bb4dbb0168a04870ec8` PASS: 390x844 and 360x844 normal inputs (board: Mon/Tue full, Wed readability only); Torque, 2026-12-06T12:54:56Z; https://github.com/duffpowell-commits/Rush/pull/65#issuecomment-7457740096. artifact 15958621588, 16,863,731 bytes, SHA-256 7b34f0e4...95ca5 per Torque
- Play: `98c311966786bfdb86709bb4dbb0168a04870ec8` 7.5/10 partial play at 500x1030; 390/360 not tested; Blitzo, 2026-12-06T05:50:42Z; https://github.com/duffpowell-commits/Rush/pull/65#issuecomment-7452569593
- Note: Stacked on #64. The historical verdicts listed for this criterion are regression baselines on their own heads and never count as acceptance of main or of a later head.

### RUSH-AC-203: T-043 done_when (registered scope)
The activated Settings row stays under the same tap across text-size and contrast rebuilds at 360 and 390; PACE unchanged.

- Builder: `9a28d16a2d4d3d7f357c6701646875a9e3c1ba7b` builder CI test/android/gate success; ci, time n/a; https://github.com/duffpowell-commits/Rush/actions/runs/47756134990. conclusions read via API Dec 11
- Code review: `9a28d16a2d4d3d7f357c6701646875a9e3c1ba7b` PASS (code, no play); Blitzo, 2026-12-07T05:42:02Z; https://github.com/duffpowell-commits/Rush/pull/66#issuecomment-7473011260
- Play: `9a28d16a2d4d3d7f357c6701646875a9e3c1ba7b` FAIL: row retention (T-043 core) passed; blocking D2 = after reload at Large + HC the Settings list does not scroll; Torque, 2026-12-07 08:40 UTC (02:40 CST); Nexus board (private), entry 2026-12-07 02:40 CST. D3 (title buttons at 360) was later attributed to a reviewer harness error (board 2026-12-08 07:52 UTC); D2 stands. HOLD-66-001.
- Play: `9a28d16a2d4d3d7f357c6701646875a9e3c1ba7b` partial play, Settings only, no rating; Blitzo, 2026-12-07T06:41:10Z; https://github.com/duffpowell-commits/Rush/pull/66#issuecomment-7474104255. artifact 16033130286, SHA-256 218e4dfe...5612
- Note: Stacked on #65. Historical FAIL stands; D2 is addressed on #67 (RUSH-AC-204). The historical verdicts listed for this criterion are regression baselines on their own heads and never count as acceptance of main or of a later head.

### RUSH-AC-204: T-049 done_when (registered scope)
Settings list scrolls by touch drag and keyboard (PageDown/End) at 360 and 390, including after reload at Large text + High Contrast; title navigation, gameplay and saves unchanged.

- Builder: `deabf2366832ff6522c78ddea25eadba28dd7dc9` builder CI test/android/gate success; ci, time n/a; https://github.com/duffpowell-commits/Rush/actions/runs/47879762489. conclusions read via API Dec 11
- Code review: `deabf2366832ff6522c78ddea25eadba28dd7dc9` PASS with notes (code; build was still running at review time); Blitzo, 2026-12-07T17:36:33Z; https://github.com/duffpowell-commits/Rush/pull/67#issuecomment-7490619863
- Play: `deabf2366832ff6522c78ddea25eadba28dd7dc9` scoped PASS (settings scroll + Credits at 360/390, Large + HC after reload); O1 open: scrollbar thumb not reliably draggable (minor); Torque, 2026-12-08 07:52 UTC; Nexus board (private), entry 2026-12-08 07:52 UTC. Corrected from PARTIAL after D4 was traced to a reviewer harness input error.
- Play: `deabf2366832ff6522c78ddea25eadba28dd7dc9` intro rendered and one normal tap advanced (not full play); Vig, 2026-12-11, before 02:37 UTC; Nexus board (private), entry Vig, Dec 11 (Rush #67 artifact recovered). artifact 16087921600, 16,866,496 bytes, SHA-256 80783dcb...1151, integrity PASS; restricted private preview
- Note: Stacked on #66, so its tree carries #64-#66 too. The historical verdicts listed for this criterion are regression baselines on their own heads and never count as acceptance of main or of a later head.

## Blockers

- RUSH-AC-009b: T-028 gate (independent play, phone and readability clearance of the station correction)
- RUSH-AC-010: Owner art approval (PROTOCOL 8); none on record
- RUSH-AC-017: Only Duff. T-016 is still todo.
- RUSH-AC-018: Owner-approved external playtest (none yet)
- RUSH-AC-101: Scoped crew design + acceptance (lock: prices, hire pool, curves and save migration need scoped design first); no task registered for it yet
- RUSH-AC-102: Scoped crew design + acceptance (lock: prices, hire pool, curves and save migration need scoped design first); no task registered for it yet
- RUSH-AC-103: Scoped crew design + acceptance (lock: prices, hire pool, curves and save migration need scoped design first); no task registered for it yet
- RUSH-AC-104: Scoped crew design + acceptance (lock: prices, hire pool, curves and save migration need scoped design first); no task registered for it yet
- RUSH-AC-105: Scoped crew design + acceptance (lock: prices, hire pool, curves and save migration need scoped design first); no task registered for it yet
- RUSH-AC-106: Owner pick of the finale rule (not on record)
- RUSH-AC-108: Owner scoping before any 3D work
- RUSH-AC-109: Station-correction gates; no task registered
- RUSH-AC-110: No task registered

## Protected-rule boundary
Phase 1 (no protected change): the reviewed JSON goes into Rush as a doc plus a hand-run validator. Phase 2 (protected, Duff's call before anyone builds it): running that validator in CI or in nexus.py validate. CI enforcement and protected rules are unchanged by this draft.

## Untouched
Frozen #63 `fe1daef`, #64 `a5a8d49`, #65 `98c3119`, #66 `9a28d16`, #67 `deabf23`, #38 rule-lock `1f9ef88`. No lease taken.
