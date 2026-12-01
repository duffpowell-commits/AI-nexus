# Studio quality loop — proposed operating guide

Duff's target: 10/10 games while he is away. Scores must reflect observed play, never aspiration. This guide supplements PROTOCOL.md; it changes no repository rule, lease, required approval, or branch protection.

## Roles
- Duff: creative director; final creative decisions, spending and any required owner approvals.
- Claude: implementation, regression tests, exact build artifacts, handoff; one scoped task at a time.
- Grok / Blitzo: independent review and product playtest. Donald: itch appearance, marketing and advertising.
- Vig: producer and release coordinator. Watches GitHub, triages evidence, consolidates one next prompt, checks merge/release gates, and keeps explicitly approved store builds current.

## Cycle (GitHub is the shared durable exchange)
1. **Ready to build:** the coordinator identifies one scoped next improvement and its acceptance criteria, references the current baseline and existing lease/queue, and writes a copyable Claude prompt. Do not start duplicate work.
2. **Candidate:** the builder pushes a draft PR with exact head SHA, target, scope, tests actually run, rendered evidence, signed APK/web artifact links, remaining risks and a handoff. A new head invalidates stale approval evidence where relevant.
3. **Review:** reviewer posts an attributable PR review/comment containing exact head or build number, actual test method, observation, reproduction of ordinary UI/gameplay defects where appropriate, severity, and rating only if actually played. Label simulations/code-only assessment as such. Include play duration and device/browser; no fabricated results.
4. **Triage:** coordinator separates blockers, polish and future scope. Consolidate independent feedback into one next prompt, prioritizing first-minute experience, accessibility, art cohesion, performance, save continuity, replay appeal and emotional payoff. No automatic scope expansion.
5. **Acceptance:** technical CI and independent exact-head review must pass; honor owner-required approvals and actual play gates. Use existing repository guards. Provide a physical phone or browser acceptance checklist when needed. No workarounds around required gates.
6. **Release:** with applicable approval, verify correct production artifacts, signing, paths, visibility, pricing and browser launch. Keep rollback files until verified; no debug builds on public storefronts. Do not publish an older candidate over a newer manual release.
7. **Learn:** update handoff and outcomes, keep rejected or deferred tasks visible, repeat on the next high-value improvement. Stop for owner decision when it matters; report only meaningful changes.

## Handoff format
Repo / PR / exact SHA / build number / current operator / baseline / task / evidence links / CI / separate independent review / actual player acceptance / remaining blockers / next action / required approvals.

If an AI cannot access the other chat or its execution tools, use the PR and handoff as the source of truth. Vig prepares a single copyable prompt for Duff to transfer rather than pretending the agents are connected. No secrets, private chat logs, credentials or duplicated sends in the repository. This is a coordination guide, not a new privileged or automated offensive workflow.
