# Wash, Rinse, Regret — completion plan (Vig + Claude)

Owner direction, Dec 1: Vig plans and reviews WRR through a completed game; Claude implements. Duff remains creative director and approves major scope/release decisions. This is a proposed production roadmap within the existing full-3D remake, not authorization to expand it or publish.

## Current checkpoint
- PR #245 fryer isolated preview, exact head 89257259b7c88ff3903a54942401cb4cb191bd75, stacked on grill polish #244. It is a draft, not merged. Claude reports two baskets, timed lift/drain and accessible tap-only mode. CI/artifacts, exact-head review and phone feel remain to verify.
- Dish pit and grill are prior isolated candidates; do not merge the stack individually or overwrite public 2D builds. Retain all previous gates, save/signing identity, and approved artwork.

## Milestones in order

| Gate | Deliverable | Acceptance |
|---|---|---|
| 1. Kitchen station finish | Accept fryer; audit the existing kitchen route for stations with instant or unfinished interactions. Propose the smallest remaining station plan before adding mechanics. | All existing station actions have clear cues, accessible input, satisfying feedback, once-only rewards, save/resume and distinct believable materials. |
| 2. Complete working day | Connect the existing apartment, commute, shift and return-home loop; no new zones until route gaps are identified and approved. | Two consecutive days playable from a fresh save; meaningful choices, readable time/energy/pay feedback, no progression dead ends. |
| 3. Character and story pass | Review existing dialogue, environmental storytelling, personal character likeness, wardrobe, animations and gritty line-cook humor. | Consistent approved identity, readable portrait/landscape dialogue, coherent beginning and payoff. Major narrative additions go to Duff. |
| 4. Content and progression audit | Inventory all existing approved quests and locations; classify finished, broken, missing, optional and defer. Close essential gaps in small PRs. | A player can understand goals, finish the agreed core game, and reach a satisfying conclusion or intentional repeatable loop. No filler merely to increase length. |
| 5. Integrated mobile release candidate | Reconcile the accepted preview stack on an isolated integration branch; resolve conflicts without losing accepted behavior. | Actual Android and browser play, legacy save/upgrade and signing compatibility, performance, accessibility, orientation, interruption and all regression checks. No production export without approval. |
| 6. Release-quality review | Vig checks design cohesion, actual play evidence and technical readiness; Claude fixes prioritized defects. | 8.5/10 minimum genuine play assessment plus mandatory CI/independent review/owner gates. Aim for 10, but never invent a score. Offer Duff one clear release decision. |

## Operating loop
Vig checks current PR/CI/artifact and play evidence; reviews each milestone against a written acceptance card, ranks blockers versus polish, and prepares one next Claude brief. Claude claims only the next approved actionable task, implements on an isolated branch, posts exact head, actual tests and artifacts, and updates handoff. Grok/Blitzo can supply independent play evidence; no duplicate implementation or fabricated testing. Existing repository protections remain unchanged. Any public release, expense, major story or scope change requires Duff's approval.

## Immediate next Claude handoff
Do not start another station yet. Reconcile PR #245 against its current exact head, verify CI and the isolated signed fryer APK, and provide both portrait/landscape footage and the full-day route results. Preserve dish/grill code and geometry, save continuity and old public build. If verified, Vig will review the evidence and collect only important phone-feel feedback, then audit the current route for the next smallest completion gap. Any change that expands the agreed core game needs Duff's decision first.

## Review scorecard
Actual play only: onboarding and controls, station satisfaction, art and character cohesion, coherent progression and ending, mobile usability, reliability/save continuity, and desire to replay. Track each separately; an untested category is unverified, not zero or ten. Record device, exact build and duration.
