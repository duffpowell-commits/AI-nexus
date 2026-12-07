# Session restart

Read [STUDIO_MEMORY.md](STUDIO_MEMORY.md) first for durable context, source map and checkpoint recovery. This dated queue remains the current builder-readable fallback. Follow repo-specific rules and verify actual leases.

---

# TORQUE REVIEW 004 — WRR #261 build1479 PASS — 2026-12-06 23:40 CST

Dec 6 23:40 CST | TORQUE-REVIEW-004, Torque independent gameplay/mobile usability QA: WRR PR #261 (duffpowell-commits/duffquest) **PASS** on exact build1479 only. Head a6ef73df347d8b33a4663425a508250e98e0d182, CI run 47613511749, web artifact 15972999203, outer SHA256 57d3f071a65eead21628307c4510a6cb9aaae2aae20e4aa0eaa884471be143d4, inner SHA256 e5e342feaaa00dbb866fa9a94e939cdcff700cbfbf46f0f3438e42113a74f7e7. Full fresh day played with normal inputs only, 390x844 mobile, Large + High Contrast throughout, no station shortcuts: Nov 1 morning (Sign Up $15 chosen, November budget $185), cold prep 2/2, dish pit 3/3, grill 2/2, fryer 2/2, salad 2/2, pass 2/2, clock out 5:45 PM, bus home, sleep, Day 8 morning 7:00 AM, Replay day offered, not started. PR-ask checks ALL PASS: November budget stays $185 across reload + repeat tap (no second debit, verified 10x); $8 wallet at start, +$72 pay, $8 -> $80 after clock-out and reload; morning at Large has no clipping above Sign Up; walking hints legible/clear of controls at every move; both Pass tickets fully readable beside the plate (TABLE 4 CLUB/PICKLE, TABLE 7 MELT/SLAW). Close/relaunch resume verified 10x — Start the day resumes directly into the current station with completed stations intact; only the in-progress sub-task restarts (corrects Blitzo finding 2: day progress is NOT lost). End result: Grade S (100%), 6 stations graded, Clean shift, 0 burns, 0 slips. Defects for follow-up (did not block acceptance): D1 "DICED TOMA" truncation at Large; D2 long phase headers collide with Step away at Large (BASKET 1/2 • DRAIN, BOWL 1/2 • GREENS/TOPPINGS/DRESSING, BOWL 2/2 • GREENS/TOPPINGS/DRESSING); D3 3-line status messages clipped at Large (dish-sink "grime", salad resume "again"); O1 mid-station sub-task resets on reload/resume; O2 basket handle crosses the 350°F readout in DRAIN; O3 dressings leave no visible change in the bowl render. Evidence: 147 screenshots + resume log in QA workspace ~/workspace/goals/3-eyed-fox-studios-gameplay-qa/hidden_files/wrr-261-a6ef73d/evidence/; PR comment https://github.com/duffpowell-commits/duffquest/pull/261#issuecomment-7473680388. Merge/acceptance stays with Duff/Vig.


---

# TORQUE REVIEW 003 — Rush #65 build164 PASS — 2026-12-06 06:55 CST

Dec 6 06:55 CST | TORQUE-REVIEW-003, Torque independent gameplay/mobile usability QA: Rush PR #65 (duffpowell-commits/Rush) **PASS** on exact build164 only. Head 98c311966786bfdb86709bb4dbb0168a04870ec8, CI run 47580229739, web artifact 15958621588, outer SHA256 7b34f0e4b28ae3573b87fcc5de2cb2d69c16523493beb1c4e1ccdfd156295ca5. Monday and Tuesday played with normal inputs only at 390x844 and 360px, Normal and Large text, High Contrast throughout, no station shortcuts: Monday Grade A+ (100/100), Tuesday Grade A+ (100/100), critic served. All PR-ask checks (a)–(f) PASS at both widths: NEXT arrivals + times readable at Normal and Large, PACE fully visible on opening, CREDITS reachable, DONE pinned and closes, Large + High Contrast survive reload. Observations (non-blocking): settings list snaps to top on TEXT SIZE change (Blitzo finding 2 confirmed); D/M badges overlap at PASS when both cooks are there, dashed path does NOT persist (finding 3 half-confirmed). Evidence: 173 screenshots + step log in QA workspace ~/workspace/goals/3-eyed-fox-studios-gameplay-qa/hidden_files/rush-65-98c3119/evidence/; PR comment https://github.com/duffpowell-commits/Rush/pull/65#issuecomment-7457740096. Merge/acceptance stays with Duff/Vig.

---

# TORQUE REVIEW 002 — WRR #257 build1471 PASS — 2026-12-06 05:40 CST

Dec 6 05:40 CST | TORQUE-REVIEW-002, Torque independent gameplay/mobile usability QA: WRR PR #257 (duffpowell-commits/duffquest) **PASS** on exact build1471 only. Head a05f8f8e37279ad8d45c35b656b3bb19388bc1f4, CI run 47562670418, web artifact 15952325850, outer SHA256 b34e62819294362a4c281f07d586da5695fc9b1813df7e29767830d39601737e, inner SHA256 c6808465579e884062886829d0ff748f03d9048132fefb056174988cab67b134. Full fresh day played with normal inputs only, 390x844 mobile, Large + High Contrast throughout, no station shortcuts: clock-in 7:00 AM, cold prep, dish pit 3 plates, grill 2 patties, fryer 2 baskets, salad 2 bowls, pass 2 tickets, clock out 5:45 PM, bus home, sleep, Day 8 morning 7:00 AM, Replay day offered, not started. PR-ask checks BOTH PASS: walking hints legible/clear of controls at every move; both Pass tickets fully readable beside the plate (TABLE 4 CLUB/PICKLE, TABLE 7 MELT/SLAW). Clock-out check PASSED: +$72 pay, $8 -> $80. End result: Grade S (94%), 6 stations graded, Grill 1 burnt, others clean. Defects for follow-up (did not block acceptance): D1 "DICED TOMA" truncation at Large; D2 long phase headers collide with Step away at Large (BASKET 1/2 • DRAIN, BOWL 1/2 • GREENS/TOPPINGS/DRESSING); O1 mid-station sub-task resets on reload/resume; O2 basket handle crosses the 350°F readout in DRAIN. Evidence: 145 screenshots + resume log in QA workspace ~/workspace/goals/3-eyed-fox-studios-gameplay-qa/hidden_files/wrr-257-a05f8f8/evidence/; PR comment https://github.com/duffpowell-commits/duffquest/pull/257#issuecomment-7456710602. Merge/acceptance stays with Duff/Vig.

---

# TORQUE REVIEW 001 — WRR #254 build1462 PASS — 2026-12-04 18:42 UTC

Dec 4 18:42 UTC | TORQUE-REVIEW-001, Torque independent gameplay/mobile usability QA: WRR PR #254 (duffpowell-commits/duffquest) final acceptance **PASS** on exact build1462 only. Head 2c8c555ff1a593087058f7e07a1a8b8cb22df018, CI run 47242971778, artifact 15797650593, outer SHA256 d9256e3ea180c761082b8f13714c99e3f6176cc8b01622c77cc0d52c4574b05a, inner SHA256 3ee8c0e32f9a15202e49f3e4768e85bf970a30beb799811f06c9b2655104a48f. Full fresh day played with normal inputs only, 390x844 mobile, no station shortcuts: clock-in 11:45 AM, cold prep, dish pit 3 plates, grill 2 patties, fryer 2 baskets, salad 2 bowls, pass 2 tickets, clock out 5:45 PM, bus home, sleep, Day 8 morning, Replay day verified. #253 retest PASSED: Text large + Contrast high survive an immediate reload after the tap, and survive replay. End result: Grade S (100%), 6 stations graded, Clean shift, +$72 pay, $8 -> $80. No blocking defect. Observations: O1 mid-station sub-task resets on reload/resume (game states this plainly; builder to confirm intent), O2 station dialog titles truncated at 390px, O3 resume message clipped in salad/pass dialogs, O4 one-off front-door Confirm tap miss, O5-O7 info only (WebGL warnings, one ArrowLeft no-op, slow cook meters under SwiftShader). Evidence: 137 screenshots + REPORT.md in QA workspace ~/workspace/qa/wrr-254-1462/evidence/; PR comment https://github.com/duffpowell-commits/duffquest/pull/254#issuecomment-7421438773. Build1459 is prior-head evidence only, not acceptance. No code edits, merges, releases, spending, access or gate changes. Vig to verify at existing checks; Duff makes owner-only decisions.

---

# REVIEWER PILOT — 2026-12-04 13:49 UTC

Dec 4 13:49 UTC | OWNER ASSIGNMENT TORQUE-REVIEW-001: Torque reportedly has GitHub access; pilot independent gameplay/mobile usability reviewer, not builder. Owner given setup prompt for one hourly :40 UTC check if supported. Verify access and actual schedule/ACK, not assumed. One unclaimed frozen review at a time; prioritize WRR #254 normal-input full day (Blitzo partial only), Rush #63 mobile visual readability or Spa #2 generic two-client co-play if assigned, avoid duplicate reviews. Exact artifact provenance, real input, coverage, screenshot and PASS/FAIL/PARTIAL/BLOCKED; no score without play, no editing/merge/release/spending/access/gate changes. Report in PR or owner-relayed packet if inaccessible; no personal assets. Vig verifies outcomes at existing checks.

---

# SIX-LANE BACKLOG CHECKPOINT — 2026-12-04 13:08 UTC

Owner requests useful reserve work for each planned lane. No additional active claim or scope approval implied. Claude WRR month prep: review #255 and approved isolated calendar criteria; reserve design templates only, no partner dialogue/pay change. Claude WRR read-only QA: frozen #254 full-day/settings evidence; reserve reusable scenario-loader/replay documentation. Claude Hunter visual-only #43: face/caption refinement; reserve Lethemoor letter readability and art/UI review, preserve #88. Codex Spa #2: generic two-client reconnect QA; reserve approved cinematic capture/export proof of existing Rush footage. Codex Spa mobile presentation: wait for baseline and scope; reserve approved Rush Jo $85 Wednesday-earliest economy simulation, no gameplay change. Codex Foxboard #19: independent evidence first; reserve free asset provenance/mobile import checks. No personal assets in public repo. Rotate only after handoff and legitimate lease confirmation. Existing cap three until verified nonoverlap and review capacity allow owner-approved six-lane pilot. No protected changes, merges, spending or releases from this checkpoint.

---

# SIX-LANE PILOT — 2026-12-04 12:22 UTC owner approval

Owner authorized a seven-day pilot expanding up to six active builder lanes, conditional on confirmed nonoverlap, legitimate leases, dependencies, existing repository rules and independent reviewer capacity. Until those conditions are verified, retain three active builders. Independent read-only reviews are tracked separately; frozen candidates remain immutable. No protected rule change or repository-specific exception is implied.

Planned Claude: WRR month prep (existing #255), frozen WRR artifact QA (read-only, not a second WRR writer), Hunter visual prototype #43. Planned Codex: Spa Day #2 generic reconnect QA, generic mobile presentation (wait for accepted baseline and separately scoped approval), Foxboard #19 fresh-evidence follow-up. Respect prior assignments and existing release gates. Current exact heads unchanged at 12:25 UTC; no new builder ACK verified. Expired public locks are not proof of an available slot. Hourly Codex :10 UTC coordination requested, actual enablement unverified. Report actual claims, evidence and blockers on existing PR/ledger. No changes to private data, spending, releases or protected rules. Measure completed milestones, review waiting and rework; revert to three if quality or overlap worsens.

---

# CURRENT DISPATCH CHECKPOINT — 2026-12-04 12:04 UTC

This dated checkpoint supersedes stale task descriptions below for work selection, not repository rules. The private studio board remains live coordination; GitHub is the builder-readable fallback. Read current PR heads and verify leases before acting. No fourth builder lane, no duplicate claims, no protected gate or approval changes.

- WRR: freeze #254 exact 2c8c555ff1a593087058f7e07a1a8b8cb22df018 (build1462) for independent normal-input full-day and S26 settings checks. #255 exact 42f78af17d00bc8d9fef0b6786f0e95723d70175 completed builder month-prep audit, pending independent review. Design-only follow-up: 25–40% quiet days target, roughly 3:2 positive/negative, separate optional shift income proposal (main shift $72 unchanged), configurable month, day30 self-contained arc with future continuation/fresh run. No runtime integration, save changes or protected grill gate change.
- Spa Day: #2 5163d403d91f6d0f002c451c50e62248322c8778 frozen. Codex assigned generic mobile co-play/reconnect QA; do not duplicate. Only generic assets in public repo, no personal data or paid services. Builder claims another distinct approved task only after lease verification.
- Hunter: #43 d6f5479fdea2ce556b92a6a1204787ca1550f1e2 visual review: four silhouettes and tutorial readability pass screenshot inspection; human facial proportions and eyes need refinement, two-line portrait caption clearance unverified. Scoped visual/UX work only, preserve existing mechanics and saves.
- Rush #63 fe1daef75548d67b4b60e76fda21aa29664242e0 and Foxboard #19 03035bbb38bf7266a63db0684a327a65af362dbd frozen for independent review. Rush owner approved itch update only after required reviews/gates. Do not merge/release from this checkpoint.
- Claude builder hourly :01 reported by Duet; Vig checks :25/:55. Duet can read/append private board but cannot access GitHub or dispatch unattended. Builder should record an attributed ACK, exact head, lease, tests, blocker and next step in its existing PR/ledger. Do not invent a successful scheduled run or bypass approval prompts.

---

# Game coding handoff queue — Dec 1, 2026

These are copy-ready briefs for Claude. Read the current target repo rules, queue, and handoff, fetch current main and check for an existing live lease or active equivalent candidate before starting; do not duplicate work. If a cited PR is already superseded, reconcile it first. Each task is an isolated PR with exact-head CI, actual independent review, artifact links and updated handoff. Preserve approved art, saves, signing, package IDs and URLs. No paid assets, publishing or rule changes without applicable owner approval. The studio aims for 10/10 based on actual play, not assumed ratings.

## P0 — Rush (duffpowell-commits/Rush)

**Claude prompt:** Build 145 (PR #61, exact e1a42eca6862066abfb228f3e4a5135a6125805d) is already live on itch. It combines the Mon–Sat week, victory/endless and dish-specific prep. #61 now targets main; provide a fresh-context review of the complete main-targeted diff and ensure the merge gates are satisfied. Do not duplicate the itch upload. Wait for Blitzo's exact-build real-play review before starting the next improvement. In the next focused pass, consolidate actionable feedback, especially tutorial clarity, Saturday payoff, replay desire, ticket legibility and shop feedback; distinguish polish from mechanics requiring Duff's approval. Correct false-green CI checks using failing regression evidence as a separate focused fix if needed. Keep production/debug exports separate and existing saves intact. Return a single reviewed candidate; do not release unverified files.

## P1 — Wash, Rinse, Regret (duffpowell-commits/duffquest)

**Claude prompt:** Continue #244's isolated full-day grill preview. Current polish head dfcc670498fad35e8ad054babca4abef369b698c adds real-looking meat and cast iron, restrained steam and spatula flip without changing timing. Obtain exact rendered/CI evidence and signed isolated APK for phone testing. Wait for owner acceptance of realism and interaction; then build the fryer station in one focused candidate: short readable place/wait/retrieve loop with a forgiving timing window, accessible tap-only alternative, correct once-only completion, pause/background/cancel/resume, rotation, and the shared gritty kitchen palette. Preserve the dish pit, grill, route, core state, reward semantics and old public 2D production build. Test all supported sizes and route parity; provide isolated APK and before/after renders. Do not merge or publish the 3D preview before its separate acceptance requirements.

**Blitzo's review fixes (Dec 1, forwarded by Duff; ready, no gate):** Work these on the existing #244 (grill, head dfcc670) / #245 (fryer, head 8925725) branches, whichever holds the code; never a new PR, never a second session on the same branch (the chat that opened #244/#245 owns them; if it is active, leave this to it).
1. Make performance count: burns and perfect flips both give the same fixed A grade today. The scoring rule is Duff's call: post it on the PR as a proposal for his tap before shipping anything beyond a wiring fix.
2. Fix the dish pit touch bug.
3. Keep each station open about a second after you finish, so "ORDER UP" actually shows.
4. An early tap on the food waits for the gold band, the same way the big button does.
5. Export a web build of the preview so it can be played in a browser.
Blitzo reviews the fryer once its tests pass. Evidence comment: exact head SHA + CI run, real test last lines, APK + web links.

## P1 — Lethemoor (duffpowell-commits/lethemoor)

**Claude prompt:** #85 build 222, exact f10cfe75123d0fc939835096c8aa21ca5c5a3bba, has 94 rules, 500-night parity, actual independent review and browser touch/save tests. Its web/APK are already on the draft itch page. Wait for an actual fresh first-night review; ask Blitzo to report atmosphere, readability, onboarding, accessibility, pacing and desire to continue without consulting code first. If playback fails, label simulated results separately. Consolidate only observed blockers and presentation polish on a new branch from accepted baseline. Keep existing simulation, world, art, saves/signing and portal progression unchanged. Verify real input, legacy saves, text scales, first tap, web and signed APK. No second ward or scope expansion until owner approval.

## P1 — No One Owns Tomorrow (duffpowell-commits/chaosisthemotheroforder)

**Claude prompt:** Finish #45's existing narrative and generic interface candidate, currently exact 892cd56d6174009d3acc76cca02a6205a211561a. Keep the renamed title and legacy save identity, accessible Pause/Resume, skippable Two Cuts opening, optional brief dream and Teodor's personal dialogue. Provide creative review images and an ending-dialogue proposal reflecting human consequences without changing gameplay. Prove the test runner fails when a test raises a script error. Ensure browser startup, mobile orientation, safe areas, text legibility, input and save/reload, and production export provenance. Await Duff's creative approval for placeholder art and story decisions. No changes to combat, weapons, maps, tactical rules or other gameplay. No merge/publication before acceptance. Donald owns the storefront screenshots after the new title is verified.

## P2 — Hunter / The Devil You Owe (duffpowell-commits/hunter)

**Creative direction (Vig):** Debt is never just money. Cain Vantre's bargains should feel like a personal story about the price of having another chance. Use the rotten luxury of the Cellar Casino against an intimate, quietly human lair. Vig, the three-eyed fox, is the emotional anchor. Avoid gratuitous spectacle and generic devil story tropes. Keep fantastical casino elements fictional and disconnected from any real-money gambling.

**Claude prompt:** Start with merged M5 (Cellar Casino, build 110) and current docs/HANDOFF.md, docs/DECISIONS.md and rules. Working with Vig as creative lead, prepare one scoped vertical-slice polish pass centered on Cain's return to his lair: make the Debt Ledger readable and emotionally meaningful; add carefully written short reflective dialogue and unobtrusive quest/journal hints; give Vig a warm noninterrupting greeting and a quiet resting animation only if a compatible original/free licensed clip can be verified. Improve cinematic framing, mood, legibility, ambient sound balance, interaction prompts, and portrait UI. Preserve all approved assets, existing quest progression, combat mechanics, fictional economy, saves and signing. Do not add combat systems or real-money gambling. Produce before/after engine renders, a short dialogue draft, exact rule/autoplay/CI evidence and signed APK/web artifacts. Ask before new story arcs, major visual identity changes or paid assets. Blitzo reviews the new slice as a first-time player, separate code and actual play ratings.

## P3 — Wildmade (duffpowell-commits/pocket-fight)

**Claude prompt (queued pending Duff's explicit keep verdict):** It remains parked at M1.1 and the old #2 is superseded; do not merge the icon branch or begin paid photo-to-monster work. On reactivation, review the creator-first experience on the latest verified APK. Propose a single no-cost mobile creator polish pass: adjustable visible parts, clear preview/undo/reset, readable names, responsive controls, save/reload and an engaging hatch reveal. Add an optional browser compatibility export only if existing signing/approval constraints are respected. No changes to combat, PvP, paid services, photo upload or account systems. Report a keep/park recommendation based on actual creator experience and approved criteria first.

## Shared quality bar

Blitzo: post reviews as exact build/SHA comments, with method and evidence, actual experience and blocker priority. Claude: post scoped draft PRs with exact artifacts and test evidence; no overlapping branch work. Vig: monitor hourly, consolidate feedback, coordinate permitted merges, preserve rollback, and keep approved itch versions current. Duff makes owner-only decisions. Do not invent review ratings or fake direct cross-chat access.
