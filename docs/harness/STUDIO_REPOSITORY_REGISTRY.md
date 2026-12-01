# Studio repository registry and routine entry point

Use this single registry with [GAME_HANDOFF_QUEUE.md](GAME_HANDOFF_QUEUE.md) and [STUDIO_QUALITY_LOOP.md](STUDIO_QUALITY_LOOP.md). Repository names verified against the owner's GitHub repository inventory on 2026-12-01. This is an inventory, not permission to access or modify a repository.

| Repository | Purpose | Routine scope |
|---|---|---|
| duffpowell-commits/AI-nexus | Shared queue and harness | Coordination |
| duffpowell-commits/Rush | Rush | Active, jam priority |
| duffpowell-commits/duffquest | Wash, Rinse, Regret | Active, isolated preview only |
| duffpowell-commits/lethemoor | Lethemoor | Active |
| duffpowell-commits/chaosisthemotheroforder | No One Owns Tomorrow | Active, narrative/presentation/generic QA only |
| duffpowell-commits/hunter | The Devil You Owe | Active |
| duffpowell-commits/pocket-fight | Wildmade | Parked pending Duff's keep decision |
| duffpowell-commits/Foxboard | Studio asset tooling | Approved queued work only |
| duffpowell-commits/Foxboard-forge | Asset tooling placeholder | Inventory only until approved |
| duffpowell-commits/godot-game-starter | Shared Godot foundation | Approved queued work only; respect locked rules |
| duffpowell-commits/3-eyed-fox | Studio presence | Approved queue only; no unapproved publication |

## Hourly worker startup

1. Load this registry and the game queue from the same branch; reconcile against latest repository handoffs and current PR state. No manual repo name entry.
2. Use only GitHub access provided by the scheduled environment. Verify read permissions for each active queued repository. If access is unavailable or 403, record that specific failure and continue with available, explicitly approved work. Do not repeatedly ask Duff for the same information or try alternate credentials, access routes or permission bypasses.
3. Select one highest-priority actionable, unclaimed task. Skip parked, already merged, superseded, or externally blocked work. Respect existing leases and project rules.
4. Follow the existing quality loop; store exact head, tests, CI, evidence links, ownership and next action in the authorized repository handoff/PR. Do not confuse a queued task with approval to release, spend, change rules, or expand scope.
5. At the end, report only new meaningful results or a consolidated actionable access blocker. Never claim access, implementation or test results that were not actually verified.

The scheduled provider may require initial repository authorization through its own UI. This file removes repeated name collection, not the provider's permission requirement. Adding a new repository to this registry is a coordinator maintenance task, not a request for Duff to retype the existing list.
