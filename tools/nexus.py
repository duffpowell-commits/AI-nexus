#!/usr/bin/env python3
"""nexus.py: the studio harness CLI. Python 3.9+ standard library only, no installs.

One central task queue (studio/tasks.json), a capability registry (studio/agents.json), a repo
manifest with dependencies (studio/repos.json), atomic task leases stored as Git refs on this
repo's remote (refs/heads/lock/<task-id>), and append-only ledgers for usage/cost and outcomes.
Any AI that can run git can use it. An AI with only the GitHub API can do the same lease steps
by hand (PROTOCOL.md, "Leases without a shell").

Commands (run from the AI-nexus clone; `python3 tools/nexus.py <cmd> -h` for flags):
  validate                     check every studio/ and ledger/ file against its schema
  next --agent A               the best task A can take now (unblocked, unleased, capable)
  claim TASK --agent A         take the lease (atomic; fails if someone else holds it)
  heartbeat TASK --agent A     extend your lease (fails if you lost it)
  release TASK --agent A       drop your lease (only if it is still yours)
  locks                        every lease, live or expired
  stale                        expired leases: work another AI can resume
  takeover TASK --agent A      take an expired lease (compare-and-swap; never a live one)
  status                       completion per project and milestone
  deps [REPO]                  what a repo depends on and what depends on it
  recommend TASK               which agents fit a task, best first
  route JOB [--task T]         pinned model + effort for a job type (Opus first; Fable after 2 failed attempts)
  handoff --repo PATH          a handoff block from a repo's real git state (+ last checkpoint with --task)
  checkpoint TASK --agent A    record full SHAs + verification level on your lease ref (survives a dead workspace)
  checkpoints TASK             every checkpoint recorded for a task
  bundle TASK --agent A        push failed? write a git bundle + SHA-256 manifest to hand to the next session
  resume BUNDLE --repo PATH    verify a bundle's hash and base, then recreate its branch at the exact head
  usage add|report             token / cost ledger
  outcome add                  record how a finished task went
  bench                        per-agent performance from the outcome + usage ledgers
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import secrets
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOCK_PREFIX = "refs/heads/lock/"
DEFAULT_LEASE_MIN = 120
TASK_ID = re.compile(r"^T-\d{3,}$")
STATUSES = ("todo", "doing", "blocked", "review", "done", "cut")
PRIORITIES = ("P0", "P1", "P2", "P3")
CHECKPOINTS = "checkpoints.jsonl"
# How far a commit is verified, lowest first. `bundle` = a portable file, not on GitHub.
LEVELS = ("local", "bundle", "pushed", "ci-exact", "device", "live")
EVIDENCE_LEVELS = ("ci-exact", "device", "live")
BUNDLE_FORMAT = "nexus-bundle-1"


class NexusError(Exception):
    pass


# ---------------------------------------------------------------- files

def path(*parts):
    return os.path.join(os.environ.get("NEXUS_ROOT", ROOT), *parts)


def load_json(rel):
    with open(path(rel), encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(rel):
    p = path(rel)
    if not os.path.exists(p):
        return []
    rows = []
    with open(p, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if not line or line.startswith("//"):
                continue
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError as e:
                raise NexusError(f"{rel}:{n}: bad JSON ({e.msg})")
    return rows


def append_jsonl(rel, row):
    with open(path(rel), "a", encoding="utf-8") as f:
        f.write(json.dumps(row, sort_keys=True) + "\n")


OUTCOME_RESULTS = ("pass", "fail", "abandoned", "reverted")


def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(s):
    return dt.datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc)


# ---------------------------------------------------------------- validation

def validate():
    """Return a list of problems (empty = valid)."""
    errs = []
    try:
        repos = load_json("studio/repos.json")
        agents = load_json("studio/agents.json")
        tasks = load_json("studio/tasks.json")
    except (OSError, json.JSONDecodeError) as e:
        return [f"cannot read studio files: {e}"]

    repo_names = set()
    for r in repos.get("repos", []):
        n = r.get("name")
        if not n:
            errs.append("repos.json: a repo has no name")
            continue
        if n in repo_names:
            errs.append(f"repos.json: duplicate repo {n}")
        repo_names.add(n)
        for k in ("role", "visibility", "state"):
            if k not in r:
                errs.append(f"repos.json: {n} missing {k}")
        if r.get("visibility") not in ("public", "private"):
            errs.append(f"repos.json: {n} visibility must be public or private")
    for r in repos.get("repos", []):
        for d in r.get("depends_on", []):
            if d.get("repo") not in repo_names:
                errs.append(f"repos.json: {r.get('name')} depends on unknown repo {d.get('repo')}")
    if _cycle(repos.get("repos", [])):
        errs.append("repos.json: dependency cycle: " + " -> ".join(_cycle(repos.get("repos", []))))

    caps = set(agents.get("capabilities", {}))
    agent_ids = set()
    for a in agents.get("agents", []):
        aid = a.get("id")
        if not aid or not re.match(r"^[a-z][a-z0-9-]*$", aid):
            errs.append(f"agents.json: bad agent id {aid!r}")
            continue
        agent_ids.add(aid)
        for c in a.get("capabilities", []):
            if c not in caps:
                errs.append(f"agents.json: {aid} has undefined capability {c}")

    ids = set()
    for t in tasks.get("tasks", []):
        tid = t.get("id", "")
        where = f"tasks.json: {tid or '(no id)'}"
        if not TASK_ID.match(tid):
            errs.append(f"{where}: id must look like T-001")
        if tid in ids:
            errs.append(f"{where}: duplicate id")
        ids.add(tid)
        for k in ("title", "repo", "priority", "status", "needs", "done_when"):
            if k not in t:
                errs.append(f"{where}: missing {k}")
        if t.get("owner") and t["owner"] not in agent_ids:
            errs.append(f"{where}: unknown owner {t['owner']}")
        if t.get("repo") not in repo_names:
            errs.append(f"{where}: unknown repo {t.get('repo')}")
        if t.get("priority") not in PRIORITIES:
            errs.append(f"{where}: priority must be one of {PRIORITIES}")
        if t.get("status") not in STATUSES:
            errs.append(f"{where}: status must be one of {STATUSES}")
        for c in t.get("needs", []):
            if c not in caps:
                errs.append(f"{where}: needs undefined capability {c}")
        if not t.get("done_when"):
            errs.append(f"{where}: done_when must list at least one checkable condition")
        if t.get("status") == "done" and not t.get("evidence"):
            errs.append(f"{where}: done without evidence (a merged PR, run or release link)")
        if t.get("approval") and t.get("status") == "done" and not t.get("approved_by"):
            errs.append(f"{where}: needs human approval ({t['approval']}) but has no approved_by")
    for t in tasks.get("tasks", []):
        for d in t.get("depends_on", []):
            if d not in ids:
                errs.append(f"tasks.json: {t.get('id')} depends on unknown task {d}")

    routing, rerrs = _load_routing()
    errs += rerrs
    job_types = set((routing or {}).get("job_types", {}))
    models = {t.get("model") for t in (routing or {}).get("tiers", {}).values()}
    for t in tasks.get("tasks", []):
        if "job_type" in t and routing is not None and t["job_type"] not in job_types:
            errs.append(f"tasks.json: {t.get('id')}: unknown job_type {t['job_type']} (see studio/routing.json)")

    for rel, need in (("ledger/usage.jsonl", ("ts", "agent", "source")),
                      ("ledger/outcomes.jsonl", ("ts", "agent", "task", "result"))):
        try:
            for i, row in enumerate(load_jsonl(rel), 1):
                for k in need:
                    if k not in row:
                        errs.append(f"{rel} row {i}: missing {k}")
                if row.get("agent") and row["agent"] not in agent_ids:
                    errs.append(f"{rel} row {i}: unknown agent {row['agent']}")
                if rel.endswith("outcomes.jsonl"):
                    if "result" in row and row["result"] not in OUTCOME_RESULTS:
                        errs.append(f"{rel} row {i}: result must be one of {', '.join(OUTCOME_RESULTS)}")
                    if "ci_first_try" in row and not isinstance(row["ci_first_try"], bool):
                        errs.append(f"{rel} row {i}: ci_first_try must be true or false")
                    if "model" in row and routing is not None and row["model"] not in models:
                        errs.append(f"{rel} row {i}: model {row['model']} is not a tier in studio/routing.json")
                    rb = row.get("review_blockers")
                    if "review_blockers" in row and (isinstance(rb, bool) or not isinstance(rb, int) or rb < 0):
                        errs.append(f"{rel} row {i}: review_blockers must be a whole number >= 0")
        except NexusError as e:
            errs.append(str(e))
    return errs


def _cycle(repos):
    graph = {r.get("name"): [d.get("repo") for d in r.get("depends_on", [])] for r in repos}
    state = {}

    def visit(n, trail):
        state[n] = 1
        for m in graph.get(n, []):
            if state.get(m) == 1:
                return trail + [n, m]
            if m in graph and not state.get(m):
                c = visit(m, trail + [n])
                if c:
                    return c
        state[n] = 2
        return None

    for n in graph:
        if not state.get(n):
            c = visit(n, [])
            if c:
                return c
    return None


# ---------------------------------------------------------------- git leases

def git(*args, cwd=None, env=None, check=True, input=None):
    e = dict(os.environ)
    e.setdefault("GIT_AUTHOR_NAME", "nexus-lease")
    e.setdefault("GIT_AUTHOR_EMAIL", "nexus-lease@users.noreply.github.com")
    e.setdefault("GIT_COMMITTER_NAME", e["GIT_AUTHOR_NAME"])
    e.setdefault("GIT_COMMITTER_EMAIL", e["GIT_AUTHOR_EMAIL"])
    if env:
        e.update(env)
    p = subprocess.run(["git", *args], cwd=cwd or path(), env=e, input=input,
                       capture_output=True, text=True)
    if check and p.returncode != 0:
        raise NexusError(f"git {' '.join(args)} failed: {p.stderr.strip() or p.stdout.strip()}")
    return p


def remote():
    return os.environ.get("NEXUS_REMOTE", "origin")


def remote_locks():
    """{task_id: sha} for every lease ref on the remote."""
    out = git("ls-remote", remote(), LOCK_PREFIX + "*").stdout
    locks = {}
    for line in out.splitlines():
        sha, ref = line.split("\t")
        locks[ref[len(LOCK_PREFIX):]] = sha
    return locks


def read_lease(task, sha):
    git("fetch", "--quiet", "--no-tags", remote(), f"+{LOCK_PREFIX}{task}:refs/nexus/{task}")
    body = git("show", f"{sha}:lease.json").stdout
    return json.loads(body)


def read_checkpoints_text(sha):
    p = git("show", f"{sha}:{CHECKPOINTS}", check=False)
    return p.stdout if p.returncode == 0 else ""


def _lease_commit(lease, parent=None, checkpoints=None):
    """One commit on the lease ref: lease.json, plus checkpoints.jsonl carried forward from the parent."""
    if checkpoints is None and parent:
        checkpoints = read_checkpoints_text(parent)
    blob = git("hash-object", "-w", "--stdin", input=json.dumps(lease, indent=2) + "\n").stdout.strip()
    entries = [f"100644 blob {blob}\tlease.json"]
    if checkpoints:
        cblob = git("hash-object", "-w", "--stdin", input=checkpoints).stdout.strip()
        entries.append(f"100644 blob {cblob}\t{CHECKPOINTS}")
    tree = git("mktree", input="\n".join(entries) + "\n").stdout.strip()
    args = ["commit-tree", tree, "-m", f"lease {lease['task']} {lease['agent']} until {lease['expires_at']}"]
    if parent:
        args[2:2] = ["-p", parent]
    return git(*args).stdout.strip()


def _push(spec, lease_expect=None):
    args = ["push", "--quiet", "--no-verify"]
    # --no-verify: a lease ref is not code; the game repos' pre-push guard is for branches with code.
    if lease_expect:
        ref, sha = lease_expect
        args.append(f"--force-with-lease={ref}:{sha}")
    args += [remote(), spec]
    return git(*args, check=False)


def session_id(explicit=None):
    """Which session this is: --session, else $NEXUS_SESSION, else an id generated once per clone.

    A new workspace is a new clone, so it gets a new id and can't touch a live lease from a dead
    one by accident. To resume that lease on purpose, pass the dead session's id (`locks` shows it)."""
    if explicit:
        return explicit
    if os.environ.get("NEXUS_SESSION"):
        return os.environ["NEXUS_SESSION"]
    f = path(".nexus", "session")
    try:
        with open(f, encoding="utf-8") as fh:
            sid = fh.read().strip()
        if sid:
            return sid
    except OSError:
        pass
    sid = "s-" + secrets.token_hex(6)
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w", encoding="utf-8") as fh:
        fh.write(sid + "\n")
    return sid


def _check_holder(task, cur, agent, session):
    if cur.get("agent") != agent:
        raise NexusError(f"{task} is leased by {cur.get('agent')}, not {agent}")
    held = cur.get("session") or ""
    if held and held != session:
        raise NexusError(f"{task} is held by {agent} session {held}, not this session ({session}). "
                         f"Resuming that workspace? pass --session {held}. Otherwise wait for it to expire "
                         f"({cur.get('expires_at')}) and use takeover.")


def make_lease(task, agent, minutes, branch=None, session=None, note=None):
    t = now()
    return {"task": task, "agent": agent, "session": session or "", "branch": branch or "",
            "note": note or "", "claimed_at": iso(t),
            "expires_at": iso(t + dt.timedelta(minutes=minutes))}


def claim(task, agent, minutes=DEFAULT_LEASE_MIN, branch=None, session=None, note=None):
    _known_task(task)
    session = session_id(session)
    sha = _lease_commit(make_lease(task, agent, minutes, branch, session, note))
    p = _push(f"{sha}:{LOCK_PREFIX}{task}")
    if p.returncode != 0:
        held = remote_locks().get(task)
        who = read_lease(task, held) if held else {}
        if who.get("expires_at") and parse_iso(who["expires_at"]) <= now():
            # Released or expired lease still on the remote: take it with compare-and-swap.
            return takeover(task, agent, minutes, session=session, branch=branch, note=note)[0]
        raise NexusError(f"{task} is already leased by {who.get('agent', '?')} until "
                         f"{who.get('expires_at', '?')} (push refused: {p.stderr.strip()[:120]})")
    return sha


def heartbeat(task, agent, minutes=DEFAULT_LEASE_MIN, note=None, session=None):
    held = remote_locks().get(task)
    if not held:
        raise NexusError(f"{task} has no lease; claim it first")
    cur = read_lease(task, held)
    if cur.get("released"):
        # Extending a released lease would hide the task from `locks` yet block claim/takeover.
        raise NexusError(f"{task}'s lease was released; claim it again first")
    _check_holder(task, cur, agent, session_id(session))
    new = dict(cur, expires_at=iso(now() + dt.timedelta(minutes=minutes)))
    if note is not None:
        new["note"] = note
    sha = _lease_commit(new, parent=held)
    p = _push(f"{sha}:{LOCK_PREFIX}{task}")  # fast-forward only: fails if it changed hands
    if p.returncode != 0:
        raise NexusError(f"heartbeat refused, the lease changed: {p.stderr.strip()[:160]}")
    return sha


def release(task, agent, session=None):
    held = remote_locks().get(task)
    if not held:
        return False
    cur = read_lease(task, held)
    if cur.get("agent") != agent:
        raise NexusError(f"{task} is leased by {cur.get('agent')}, not {agent}; not releasing")
    _check_holder(task, cur, agent, session_id(session))
    # Release = expire now, as a fast-forward commit (works where ref deletion is not allowed,
    # e.g. some sandbox git proxies). The ref stays; claim/takeover treat it as free.
    done = dict(cur, expires_at=iso(now()), released=True, note=cur.get("note", ""))
    sha = _lease_commit(done, parent=held)
    p = _push(f"{sha}:{LOCK_PREFIX}{task}")
    if p.returncode != 0:
        raise NexusError(f"release refused, the lease changed: {p.stderr.strip()[:160]}")
    # Tidy up: delete the ref if allowed (compare-and-swap on our own release commit). Best effort.
    # Kept when it holds checkpoints: they are the task's verification history.
    if not read_checkpoints_text(sha):
        _push(f":{LOCK_PREFIX}{task}", lease_expect=(LOCK_PREFIX + task, sha))
    return True


def takeover(task, agent, minutes=DEFAULT_LEASE_MIN, session=None, branch=None, note=None):
    held = remote_locks().get(task)
    if not held:
        return claim(task, agent, minutes, session=session, branch=branch, note=note)
    cur = read_lease(task, held)
    if parse_iso(cur["expires_at"]) > now():
        raise NexusError(f"{task} is live: {cur['agent']} holds it until {cur['expires_at']}")
    how = "released" if cur.get("released") else f"expired {cur['expires_at']}"
    inherited = None if cur.get("released") else cur.get("branch")  # resume their branch, unless they finished
    new = make_lease(task, agent, minutes, branch=branch or inherited, session=session_id(session),
                     note=note or f"resumed from {cur['agent']} ({how}); their last note: {cur.get('note', '')}")
    sha = _lease_commit(new, parent=held)
    # Compare-and-swap: only replaces the exact expired lease we read.
    p = _push(f"{sha}:{LOCK_PREFIX}{task}", lease_expect=(LOCK_PREFIX + task, held))
    if p.returncode != 0:
        raise NexusError(f"takeover lost a race: {p.stderr.strip()[:160]}")
    return sha, cur


def all_leases():
    out = []
    for task, sha in sorted(remote_locks().items()):
        try:
            lease = read_lease(task, sha)
        except (NexusError, json.JSONDecodeError):
            lease = {"task": task, "agent": "?", "expires_at": "1970-01-01T00:00:00Z"}
        lease["live"] = parse_iso(lease["expires_at"]) > now()
        if lease.get("released"):
            continue  # released leases are free; nothing to resume
        out.append(lease)
    return out


# ---------------------------------------------------------------- queue

def _known_task(task):
    if not any(t["id"] == task for t in load_json("studio/tasks.json")["tasks"]):
        raise NexusError(f"unknown task {task} (add it to studio/tasks.json first)")


# ---------------------------------------------------------------- model routing

ROUTING = "studio/routing.json"


def _load_routing():
    """(routing dict or None if the file is absent, list of problems)."""
    if not os.path.exists(path(ROUTING)):
        return None, []
    try:
        r = load_json(ROUTING)
    except (OSError, json.JSONDecodeError) as e:
        return None, [f"routing.json: cannot read: {e}"]
    errs = []
    tiers = r.get("tiers", {})
    efforts = r.get("efforts", [])
    esc = r.get("escalation", {})
    for name in ("opus", "fable"):
        if not (tiers.get(name) or {}).get("model"):
            errs.append(f"routing.json: tier {name} needs a model")
    if esc.get("from") != "opus" or esc.get("to") != "fable":
        errs.append("routing.json: escalation must go from opus to fable")
    n = esc.get("after_failures")
    if isinstance(n, bool) or not isinstance(n, int) or n < 2:
        errs.append("routing.json: escalation.after_failures must be a whole number >= 2 (Opus first)")
    for res in esc.get("count_results", []):
        if res not in OUTCOME_RESULTS:
            errs.append(f"routing.json: escalation counts unknown result {res}")
    if not esc.get("count_results"):
        errs.append("routing.json: escalation.count_results must name at least one result")
    fable_efforts = esc.get("fable_efforts", [])
    never = set(r.get("never_fable", []))
    jobs = r.get("job_types", {})
    if not jobs:
        errs.append("routing.json: no job_types")
    for j in never:
        if j not in jobs:
            errs.append(f"routing.json: never_fable names unknown job type {j}")
    for j, spec in jobs.items():
        if "model" in spec or "tier" in spec:
            errs.append(f"routing.json: {j}: do not pin a tier; every job starts on opus")
        if spec.get("opus_effort") not in efforts:
            errs.append(f"routing.json: {j}: opus_effort must be one of {efforts}")
        if not isinstance(spec.get("fable_eligible"), bool):
            errs.append(f"routing.json: {j}: fable_eligible must be true or false")
        if spec.get("fable_eligible"):
            if j in never:
                errs.append(f"routing.json: {j} is in never_fable but marked fable_eligible")
            if spec.get("fable_effort") not in fable_efforts:
                errs.append(f"routing.json: {j}: fable_effort must be one of {fable_efforts}")
        elif "fable_effort" in spec:
            errs.append(f"routing.json: {j}: fable_effort set on a job that is not fable_eligible")
    return r, errs


def failed_attempts(task, model):
    """Failed outcome rows recorded for this task on this model (escalation evidence)."""
    r, _ = _load_routing()
    counted = set((r or {}).get("escalation", {}).get("count_results", ("fail", "reverted")))
    return [row for row in load_jsonl("ledger/outcomes.jsonl")
            if row.get("task") == task and row.get("model") == model and row.get("result") in counted]


def route(job, task=None):
    """The pinned model + effort for a job type, applying the Opus-first escalation rule."""
    r, errs = _load_routing()
    if r is None:
        raise NexusError(f"{ROUTING} is missing")
    if errs:
        raise NexusError("routing.json is invalid: " + "; ".join(errs))
    jobs = r["job_types"]
    if job not in jobs:
        raise NexusError(f"unknown job type {job} (one of: {', '.join(sorted(jobs))})")
    spec, esc, tiers = jobs[job], r["escalation"], r["tiers"]
    need = esc["after_failures"]
    fails = len(failed_attempts(task, tiers["opus"]["model"])) if task else 0
    out = {"job_type": job, "task": task, "opus_failures": fails, "needed_for_fable": need,
           "fable_eligible": spec["fable_eligible"]}
    if spec["fable_eligible"] and fails >= need:
        out.update(tier="fable", model=tiers["fable"]["model"], effort=spec["fable_effort"],
                   why=f"{fails} failed Opus attempts on {task} (rule: Fable after {need})")
    else:
        out.update(tier="opus", model=tiers["opus"]["model"], effort=spec["opus_effort"])
        if not spec["fable_eligible"]:
            out["why"] = f"{job} never escalates to Fable"
        elif not task:
            out["why"] = f"Opus first; pass --task to count failed attempts (Fable after {need})"
        else:
            out["why"] = f"Opus first: {fails} of {need} failed Opus attempts on {task}"
    return out


def agent_caps(agent):
    for a in load_json("studio/agents.json")["agents"]:
        if a["id"] == agent:
            return set(a["capabilities"])
    raise NexusError(f"unknown agent {agent} (see studio/agents.json)")


def project_rank():
    return {r["name"]: r.get("rank", 99) for r in load_json("studio/repos.json")["repos"]}


def ready_tasks(leased=None):
    tasks = load_json("studio/tasks.json")["tasks"]
    done = {t["id"] for t in tasks if t["status"] in ("done", "cut")}
    leased = set(leased or ())
    rank = project_rank()
    ready = [t for t in tasks if t["status"] == "todo" and t["id"] not in leased
             and all(d in done for d in t.get("depends_on", []))]
    return sorted(ready, key=lambda t: (PRIORITIES.index(t["priority"]), rank.get(t["repo"], 99), t["id"]))


def next_task(agent, leased=None):
    caps = agent_caps(agent)
    for t in ready_tasks(leased):
        if t.get("owner") and t["owner"] != agent:
            continue  # e.g. owner "duff": only Duff can do it (an approval or a GitHub setting)
        if set(t["needs"]) <= caps:
            return t
    return None


def recommend(task_id):
    t = next(t for t in load_json("studio/tasks.json")["tasks"] if t["id"] == task_id)
    need = set(t["needs"])
    stats = bench_rows()
    out = []
    for a in load_json("studio/agents.json")["agents"]:
        caps = set(a["capabilities"])
        if not need <= caps:
            continue
        s = stats.get(a["id"], {})
        pass_rate = s.get("pass_rate")
        out.append((-(pass_rate if pass_rate is not None else 0.5), len(caps - need), a["id"],
                    a.get("strengths", "")))
    out.sort()
    return [(aid, strengths) for _, _, aid, strengths in out]


def status_rows():
    tasks = load_json("studio/tasks.json")["tasks"]
    rows = {}
    for t in tasks:
        key = (t["repo"], t.get("milestone", "-"))
        r = rows.setdefault(key, {s: 0 for s in STATUSES})
        r[t["status"]] += 1
    out = []
    for (repo, ms), r in sorted(rows.items(), key=lambda kv: (project_rank().get(kv[0][0], 99), kv[0])):
        live = sum(v for k, v in r.items() if k != "cut")
        pct = round(100 * r["done"] / live) if live else 100
        out.append((repo, ms, r, pct))
    return out


def deps(repo=None):
    repos = load_json("studio/repos.json")["repos"]
    out = {}
    for r in repos:
        if repo and r["name"] != repo and not any(d["repo"] == repo for d in r.get("depends_on", [])):
            continue
        out[r["name"]] = {"depends_on": r.get("depends_on", []),
                          "used_by": [x["name"] for x in repos
                                      if any(d["repo"] == r["name"] for d in x.get("depends_on", []))]}
    return out


# ---------------------------------------------------------------- continuity

def _safe_url(url):
    """Drop user:password@ from a remote URL so tokens never reach a checkpoint or manifest."""
    return re.sub(r"(?<=//)[^/@]+@", "", url or "")


def repo_state(repo, base_ref="origin/main", fetch=True):
    """Exact git state of a working clone: full SHAs, pushed or not, dirty files."""
    def g(*a):
        p = git(*a, cwd=repo, check=False)
        return p.stdout.rstrip("\n") if p.returncode == 0 else ""

    if not os.path.isdir(repo):
        raise NexusError(f"{repo}: not a directory")
    has_origin = "origin" in g("remote").split()
    fetched = None
    if fetch and has_origin:
        # Fetch the base branch by explicit refspec too, so a narrow remote.origin.fetch can't leave it stale.
        specs = []
        if base_ref.startswith("origin/"):
            specs = [f"+refs/heads/{base_ref[7:]}:refs/remotes/{base_ref}"]
        fetched = git("fetch", "--quiet", "--no-tags", "origin", *specs, cwd=repo, check=False).returncode == 0
    head = g("rev-parse", "--verify", "--quiet", "HEAD")
    if not head:
        raise NexusError(f"{repo}: no commits yet")
    branch = g("branch", "--show-current")
    cached = g("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}") if branch else ""
    # The remote branch is read directly from origin (ls-remote), never from the local origin/<branch>
    # copy, which survives a remote delete (no prune), a narrow fetch config and a failed fetch.
    #   verified: origin answered and has the branch   missing: origin answered, no such branch
    #   cached: origin unreachable, local copy shown    none: unreachable and no local copy
    remote_head, remote_status = "", "none"
    ls = git("ls-remote", "origin", f"refs/heads/{branch}", cwd=repo, check=False) \
        if (fetch and has_origin and branch) else None
    if ls is not None and ls.returncode == 0:
        hits = [x.split("\t") for x in ls.stdout.splitlines() if x.endswith(f"\trefs/heads/{branch}")]
        remote_head, remote_status = (hits[0][0], "verified") if hits else ("", "missing")
    elif cached:
        remote_head, remote_status = cached, "cached"
    base = g("merge-base", "HEAD", base_ref)
    dirty = [line[3:] for line in g("status", "--porcelain").splitlines() if line]
    return {"repo": _safe_url(g("config", "--get", "remote.origin.url")) or os.path.abspath(repo),
            "branch": branch, "head": head, "remote_head": remote_head, "remote_status": remote_status,
            "cached_remote_head": cached, "base_ref": base_ref, "base": base,
            "pushed": remote_status == "verified" and remote_head == head, "dirty": dirty,
            "fetched": fetched}


def _held_lease(task, agent, session):
    held = remote_locks().get(task)
    if not held:
        raise NexusError(f"{task} has no lease; claim it first")
    cur = read_lease(task, held)
    if cur.get("released"):
        raise NexusError(f"{task}'s lease was released; claim it again first")
    _check_holder(task, cur, agent, session)
    return held, cur


def _append_checkpoint(task, held, cur, row, minutes):
    text = read_checkpoints_text(held) + json.dumps(row, sort_keys=True) + "\n"
    new = dict(cur, expires_at=iso(now() + dt.timedelta(minutes=minutes)),
               note=f"checkpoint {row['level']} {row['head'][:12]}" + (f": {row['note']}" if row.get("note") else ""))
    sha = _lease_commit(new, parent=held, checkpoints=text)
    p = _push(f"{sha}:{LOCK_PREFIX}{task}")  # fast-forward only, like heartbeat
    if p.returncode != 0:
        raise NexusError(f"checkpoint refused, the lease changed: {p.stderr.strip()[:160]}")
    return sha


def checkpoint(task, agent, repo=".", session=None, level=None, tests=None, evidence=None, note=None,
               base_ref="origin/main", minutes=DEFAULT_LEASE_MIN, fetch=True):
    """Record where the work is, on the task's lease ref. Also extends the lease."""
    session = session_id(session)
    held, cur = _held_lease(task, agent, session)
    st = repo_state(repo, base_ref, fetch=fetch)
    clean_pushed = st["pushed"] and not st["dirty"]
    lvl = level or ("pushed" if clean_pushed else "local")
    if lvl not in LEVELS or lvl == "bundle":
        raise NexusError(f"level must be one of {', '.join(x for x in LEVELS if x != 'bundle')} "
                         "(bundle checkpoints come from `nexus.py bundle`)")
    if lvl != "local" and not clean_pushed:
        raise NexusError(f"level {lvl} needs HEAD pushed and clean, with the remote verified by a fetch "
                         f"just now: head {st['head'][:12]}, origin/{st['branch'] or '?'} "
                         f"{st['remote_head'][:12] or 'missing'} ({st['remote_status']}), "
                         f"{len(st['dirty'])} uncommitted file(s)")
    if lvl in EVIDENCE_LEVELS and not evidence:
        raise NexusError(f"level {lvl} needs --evidence: a link to the run/test that used {st['head'][:12]}")
    row = dict(st, ts=iso(now()), task=task, agent=agent, session=session, level=lvl,
               tests=list(tests or []), evidence=evidence or "", note=note or "")
    _append_checkpoint(task, held, cur, row, minutes)
    return row


def checkpoints(task):
    held = remote_locks().get(task)
    if not held:
        return []
    git("fetch", "--quiet", "--no-tags", remote(), f"+{LOCK_PREFIX}{task}:refs/nexus/{task}")
    return [json.loads(x) for x in read_checkpoints_text(held).splitlines() if x.strip()]


def _sha256(fp):
    h = hashlib.sha256()
    with open(fp, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def bundle(task, agent, repo=".", out=None, session=None, base_ref="origin/main", base=None, tests=None):
    """Write <out> (git bundle base..HEAD) and <out>.json (manifest with SHA-256).

    Works offline. Records a `bundle` checkpoint on the lease ref when it can reach it.
    Returns (manifest, recorded)."""
    session = session_id(session)
    st = repo_state(repo, base_ref)
    if st["dirty"]:
        raise NexusError(f"{len(st['dirty'])} uncommitted file(s) would not be in the bundle; "
                         "commit them first (a local commit works offline)")
    b = base or st["base"]
    if not b:
        raise NexusError(f"no merge-base with {base_ref}; pass --base <sha that exists upstream>")
    if b == st["head"]:
        raise NexusError("nothing to bundle: HEAD is the base")
    ref = f"refs/heads/{st['branch']}" if st["branch"] else "HEAD"
    out = os.path.abspath(out or f"{task}-{st['head'][:12]}.bundle")
    git("bundle", "create", out, ref, f"^{b}", cwd=repo)
    m = {"format": BUNDLE_FORMAT, "task": task, "agent": agent, "session": session, "repo": st["repo"],
         "branch": st["branch"], "ref": ref, "base": b, "head": st["head"], "sha256": _sha256(out),
         "bytes": os.path.getsize(out), "created_at": iso(now()), "tests": list(tests or [])}
    with open(out + ".json", "w", encoding="utf-8") as f:
        json.dump(m, f, indent=2)
        f.write("\n")
    try:
        held, cur = _held_lease(task, agent, session)
        row = dict(st, base=b, ts=m["created_at"], task=task, agent=agent, session=session, level="bundle",
                   tests=m["tests"], evidence=f"bundle sha256 {m['sha256']}", note=os.path.basename(out))
        _append_checkpoint(task, held, cur, row, DEFAULT_LEASE_MIN)
        return m, True
    except NexusError as e:
        # Offline is why bundles exist; the manifest still has everything. Say why, though.
        m["not_recorded"] = str(e)
        with open(out + ".json", "w", encoding="utf-8") as f:
            json.dump(m, f, indent=2)
            f.write("\n")
        return m, False


def resume(bundle_path, repo=".", branch=None, manifest=None):
    """Verify a bundle against its manifest and origin, then create its branch at the exact head."""
    mp = manifest or bundle_path + ".json"
    try:
        with open(mp, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, json.JSONDecodeError) as e:
        raise NexusError(f"cannot read manifest {mp}: {e}")
    if m.get("format") != BUNDLE_FORMAT:
        raise NexusError(f"{mp}: not a {BUNDLE_FORMAT} manifest")
    actual = _sha256(bundle_path)
    if actual != m["sha256"]:
        raise NexusError(f"bundle hash mismatch: manifest {m['sha256'][:16]}, file {actual[:16]}. "
                         "Corrupted or tampered: do not use it.")
    bp = os.path.abspath(bundle_path)
    git("fetch", "--quiet", "--no-tags", "origin", cwd=repo, check=False)
    on_origin = git("branch", "-r", "--contains", m["base"], cwd=repo, check=False)
    if on_origin.returncode != 0 or not on_origin.stdout.strip():
        raise NexusError(f"base {m['base'][:12]} is not on this clone's origin; clone the right repo "
                         "(and fetch) first")
    v = git("bundle", "verify", bp, cwd=repo, check=False)
    if v.returncode != 0:
        raise NexusError(f"git bundle verify failed: {v.stderr.strip()[:160]}")
    heads = {}
    for line in git("bundle", "list-heads", bp, cwd=repo).stdout.splitlines():
        sha, ref = line.split(" ", 1)
        heads[ref] = sha
    if heads.get(m["ref"]) != m["head"]:
        raise NexusError(f"bundle's {m['ref']} is {heads.get(m['ref'], 'missing')}, manifest says {m['head']}")
    target = branch or m.get("branch") or f"resume/{m['task']}"
    existing = git("rev-parse", "--verify", "--quiet", f"refs/heads/{target}", cwd=repo, check=False).stdout.strip()
    if existing and existing != m["head"]:
        raise NexusError(f"branch {target} already exists at {existing[:12]}; pass --branch <new name>")
    if not existing:
        git("fetch", "--quiet", bp, f"{m['ref']}:refs/heads/{target}", cwd=repo)
    tip = git("rev-parse", f"refs/heads/{target}", cwd=repo).stdout.strip()
    if tip != m["head"]:
        raise NexusError(f"{target} ended at {tip}, expected {m['head']}")
    return target, m


def open_prs_naming(task):
    """Open PR URLs that mention the task id, via `gh api`. None when gh is unavailable (skipped)."""
    gh = os.environ.get("NEXUS_GH", "gh")
    if not shutil.which(gh) and not os.path.isfile(gh):
        return None
    owner = os.environ.get("NEXUS_GH_OWNER", "duffpowell-commits")
    try:
        p = subprocess.run([gh, "api", "-X", "GET", "search/issues", "-f",
                            f'q="{task}" is:pr is:open user:{owner}', "--jq", ".items[].html_url"],
                           capture_output=True, text=True, timeout=20)
    except (OSError, subprocess.SubprocessError):
        return None
    if p.returncode != 0:
        return None
    return [x for x in p.stdout.split() if x.startswith("http")]


# ---------------------------------------------------------------- handoff

def handoff(repo_path, task=None, next_step=None, agent=None, with_checkpoint=False, base_ref="origin/main"):
    def g(*a):
        p = git(*a, cwd=repo_path, check=False)
        return p.stdout.rstrip("\n") if p.returncode == 0 else ""

    fetched = None
    if "origin" in g("remote").split():
        fetched = git("fetch", "--quiet", "--no-tags", "origin", cwd=repo_path, check=False).returncode == 0
    branch = g("branch", "--show-current") or "(detached)"
    head = g("rev-parse", "HEAD")
    upstream = g("rev-parse", "--abbrev-ref", "@{upstream}")
    ahead_behind = g("rev-list", "--left-right", "--count", "@{upstream}...HEAD") if upstream else ""
    base = g("merge-base", "HEAD", base_ref)
    dirty = [x for x in g("status", "--porcelain").splitlines() if x]
    log = g("log", "-5", "--format=- %h %ad %s", "--date=short")
    url = _safe_url(g("config", "--get", "remote.origin.url"))
    lines = [f"## Handoff {iso(now())}" + (f" ({agent})" if agent else ""), ""]
    if task:
        lines.append(f"- Task: {task}")
    lines += [f"- Repo: {url or repo_path}", f"- Branch: `{branch}` at `{head}`"]
    if base:
        lines.append(f"- Base `{base_ref}`: `{base}`")
    remote_verified = None  # sha on origin ("" = missing), None = not checked/unreachable
    if fetched is not None and branch != "(detached)":
        ls = git("ls-remote", "origin", f"refs/heads/{branch}", cwd=repo_path, check=False)
        if ls.returncode == 0:
            hits = [x.split("\t")[0] for x in ls.stdout.splitlines() if x.endswith(f"\trefs/heads/{branch}")]
            remote_verified = hits[0] if hits else ""
            if not hits:
                lines.append(f"- Remote `{branch}`: **missing on origin** (deleted or never pushed)")
            elif hits[0] == head:
                lines.append(f"- Remote `{branch}`: `{hits[0]}` = HEAD (verified on origin)")
            else:
                lines.append(f"- Remote `{branch}`: `{hits[0]}` != HEAD (verified on origin)")
    if fetched is False:
        lines.append("- Fetch FAILED: ahead/behind below may be stale")
    ahead = "0"
    if upstream:
        behind, ahead = (ahead_behind.split() + ["?", "?"])[:2]
        cached = " (cached: fetch failed, not verified)" if fetched is False else ""
        lines.append(f"- Upstream `{upstream}`: {ahead} ahead, {behind} behind{cached}")
    else:
        lines.append("- Upstream: none (branch never pushed: push it before you stop)")
    # The verified origin SHA wins over @{upstream} counts, which a narrow fetch config can leave stale.
    if remote_verified == "":
        lines.append("- **LOCAL ONLY**: this branch is not on GitHub. Push, or run `nexus.py bundle`.")
    elif remote_verified:
        if remote_verified != head:
            behind_only = git("merge-base", "--is-ancestor", remote_verified, head, cwd=repo_path,
                              check=False).returncode == 0
            if behind_only:
                n = g("rev-list", "--count", f"{remote_verified}..HEAD")
                lines.append(f"- **LOCAL ONLY**: {n} commit(s) here are not on GitHub (it has `{remote_verified[:12]}`). "
                             "Push, or run `nexus.py bundle`.")
            else:
                lines.append(f"- **NOT HEAD**: GitHub has `{remote_verified[:12]}`, this clone is at `{head[:12]}` "
                             "(diverged or behind). Fetch it explicitly and compare before pushing.")
    elif fetched is False or (fetched is not None and branch != "(detached)"):  # ls-remote did not answer
        lines.append("- **UNVERIFIED**: GitHub could not be reached, so nothing here is confirmed there. Retry, or run `nexus.py bundle`.")
    elif not upstream or ahead not in ("0", "?"):
        lines.append("- **LOCAL ONLY**: commits here are not on GitHub. Push, or run `nexus.py bundle`.")
    if dirty:
        lines.append(f"- Uncommitted: {len(dirty)} file(s) (commit and push before you stop):")
        lines += [f"  - `{f[3:]}`" for f in dirty[:15]]
    else:
        lines.append("- Uncommitted: none")
    if with_checkpoint and task:
        try:
            cps = checkpoints(task)
        except NexusError as e:
            lines.append(f"- Last checkpoint: unavailable ({str(e)[:100]})")
        else:
            if cps:
                c = cps[-1]
                moved = "" if c["head"] == head else " (HEAD has moved since)"
                tests = "; ".join(c.get("tests") or []) or "none recorded"
                lines.append(f"- Last checkpoint: {c['level']} `{c['head']}` at {c['ts']} by {c['agent']} "
                             f"session {c.get('session') or '-'}{moved}; tests: {tests}"
                             + (f"; evidence: {c['evidence']}" if c.get("evidence") else ""))
            else:
                lines.append("- Last checkpoint: none recorded")
    lines += ["- Last commits:", *["  " + x for x in log.splitlines()]]
    lines.append(f"- Next step: {next_step or 'FILL IN: the one next action, and how to check it'}")
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------- ledgers

def usage_add(agent, source, task=None, tokens_in=None, tokens_out=None, usd=None,
              minutes=None, note=None):
    agent_caps(agent)
    row = {"ts": iso(now()), "agent": agent, "source": source}
    for k, v in (("task", task), ("tokens_in", tokens_in), ("tokens_out", tokens_out),
                 ("usd", usd), ("actions_minutes", minutes), ("note", note)):
        if v is not None:
            row[k] = v
    append_jsonl("ledger/usage.jsonl", row)
    return row


def usage_report():
    rows = load_jsonl("ledger/usage.jsonl")
    out = {}
    for r in rows:
        key = (r["ts"][:7], r["agent"])
        a = out.setdefault(key, {"tokens_in": 0, "tokens_out": 0, "usd": 0.0, "actions_minutes": 0,
                                 "rows": 0, "estimated_rows": 0})
        a["rows"] += 1
        if r.get("source") != "invoice":
            a["estimated_rows"] += 1
        for k in ("tokens_in", "tokens_out", "actions_minutes"):
            a[k] += int(r.get(k) or 0)
        a["usd"] += float(r.get("usd") or 0)
    return out


def outcome_add(agent, task, result, ci_first_try=None, review_blockers=None, minutes=None,
                pr=None, note=None, model=None):
    agent_caps(agent)
    if result not in OUTCOME_RESULTS:
        raise NexusError("result must be pass, fail, abandoned or reverted")
    row = {"ts": iso(now()), "agent": agent, "task": task, "result": result}
    for k, v in (("ci_first_try", ci_first_try), ("review_blockers", review_blockers),
                 ("minutes", minutes), ("pr", pr), ("note", note), ("model", model)):
        if v is not None:
            row[k] = v
    append_jsonl("ledger/outcomes.jsonl", row)
    return row


def bench_rows():
    outcomes = load_jsonl("ledger/outcomes.jsonl")
    usage = load_jsonl("ledger/usage.jsonl")
    out = {}
    for r in outcomes:
        a = out.setdefault(r["agent"], {"tasks": 0, "pass": 0, "ci_first": 0, "ci_known": 0,
                                        "blockers": 0, "usd": 0.0})
        a["tasks"] += 1
        a["pass"] += r["result"] == "pass"
        if "ci_first_try" in r:
            a["ci_known"] += 1
            a["ci_first"] += bool(r["ci_first_try"])
        a["blockers"] += int(r.get("review_blockers") or 0)
    for r in usage:  # invoice rows only: estimates/meters overlap invoices and are not real cost
        if r["agent"] in out and r.get("source") == "invoice":
            out[r["agent"]]["usd"] += float(r.get("usd") or 0)
    for a in out.values():
        a["pass_rate"] = a["pass"] / a["tasks"] if a["tasks"] >= 3 else None  # <3 = too few to rank
        a["usd_per_pass"] = round(a["usd"] / a["pass"], 2) if a["pass"] and a["usd"] else None
    return out


# ---------------------------------------------------------------- CLI

def main(argv=None):
    ap = argparse.ArgumentParser(prog="nexus.py", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("validate")
    p = sub.add_parser("next"); p.add_argument("--agent", required=True)
    p.add_argument("--offline", action="store_true", help="ignore leases (no network)")
    for name in ("claim", "heartbeat", "takeover"):
        p = sub.add_parser(name); p.add_argument("task"); p.add_argument("--agent", required=True)
        p.add_argument("--minutes", type=int, default=DEFAULT_LEASE_MIN)
        p.add_argument("--branch"); p.add_argument("--session"); p.add_argument("--note")
    p = sub.add_parser("release"); p.add_argument("task"); p.add_argument("--agent", required=True)
    p.add_argument("--session")
    sub.add_parser("locks"); sub.add_parser("stale"); sub.add_parser("status")
    p = sub.add_parser("deps"); p.add_argument("repo", nargs="?")
    p = sub.add_parser("recommend"); p.add_argument("task")
    p = sub.add_parser("handoff"); p.add_argument("--repo", default=".")
    p.add_argument("--task"); p.add_argument("--next"); p.add_argument("--agent")
    p.add_argument("--base-ref", default="origin/main")
    p = sub.add_parser("checkpoint"); p.add_argument("task"); p.add_argument("--agent", required=True)
    p.add_argument("--repo", default="."); p.add_argument("--session")
    p.add_argument("--level", choices=[x for x in LEVELS if x != "bundle"])
    p.add_argument("--tests", action="append", help="a real last line, e.g. 'OK' or 'TESTS PASS' (repeatable)")
    p.add_argument("--evidence", help="link to the run that used this exact SHA (ci-exact/device/live)")
    p.add_argument("--note"); p.add_argument("--base-ref", default="origin/main")
    p.add_argument("--minutes", type=int, default=DEFAULT_LEASE_MIN)
    p = sub.add_parser("checkpoints"); p.add_argument("task"); p.add_argument("--json", action="store_true")
    p = sub.add_parser("bundle"); p.add_argument("task"); p.add_argument("--agent", required=True)
    p.add_argument("--repo", default="."); p.add_argument("--out"); p.add_argument("--session")
    p.add_argument("--base-ref", default="origin/main"); p.add_argument("--base")
    p.add_argument("--tests", action="append")
    p = sub.add_parser("resume"); p.add_argument("bundle"); p.add_argument("--repo", default=".")
    p.add_argument("--branch"); p.add_argument("--manifest")
    p = sub.add_parser("usage"); us = p.add_subparsers(dest="ucmd", required=True)
    u = us.add_parser("add"); u.add_argument("--agent", required=True)
    u.add_argument("--source", required=True, choices=["invoice", "api-response", "app-meter", "estimate"])
    u.add_argument("--task"); u.add_argument("--tokens-in", type=int); u.add_argument("--tokens-out", type=int)
    u.add_argument("--usd", type=float); u.add_argument("--actions-minutes", type=int)
    u.add_argument("--note")
    us.add_parser("report")
    p = sub.add_parser("outcome"); os_ = p.add_subparsers(dest="ocmd", required=True)
    o = os_.add_parser("add"); o.add_argument("--agent", required=True); o.add_argument("--task", required=True)
    o.add_argument("--result", required=True); o.add_argument("--ci-first-try", choices=["yes", "no"])
    o.add_argument("--review-blockers", type=int); o.add_argument("--minutes", type=int)
    o.add_argument("--pr"); o.add_argument("--note")
    o.add_argument("--model", help="model that made this attempt (a tier model in studio/routing.json)")
    p = sub.add_parser("route"); p.add_argument("job"); p.add_argument("--task")
    p.add_argument("--json", action="store_true")
    sub.add_parser("bench")
    a = ap.parse_args(argv)

    try:
        if a.cmd == "validate":
            errs = validate()
            for e in errs:
                print("FAIL", e)
            print("NEXUS VALID" if not errs else f"NEXUS INVALID ({len(errs)} problems)")
            return 1 if errs else 0
        if a.cmd == "next":
            leased = [] if a.offline else [l["task"] for l in all_leases() if l["live"]]
            t = next_task(a.agent, leased)
            if not t:
                print(f"nothing ready for {a.agent}")
                return 0
            print(f"{t['id']} [{t['priority']}] {t['repo']}: {t['title']}")
            print("  done when: " + "; ".join(t["done_when"]))
            if t.get("approval"):
                print(f"  needs Duff's approval: {t['approval']}")
            return 0
        if a.cmd == "claim":
            sha = claim(a.task, a.agent, a.minutes, a.branch, a.session, a.note)
            print(f"CLAIMED {a.task} for {a.agent} session {session_id(a.session)} ({a.minutes} min) lease {sha[:8]}")
            prs = open_prs_naming(a.task)
            if prs is None:
                print("  (open-PR check skipped: gh unavailable)")
            elif prs:
                print(f"  WARNING open PRs mention {a.task}; make sure none is already doing it:")
                for u in prs:
                    print(f"    {u}")
            return 0
        if a.cmd == "heartbeat":
            heartbeat(a.task, a.agent, a.minutes, a.note, session=a.session)
            print(f"EXTENDED {a.task} {a.minutes} min")
            return 0
        if a.cmd == "release":
            print(f"RELEASED {a.task}" if release(a.task, a.agent, a.session) else f"{a.task} had no lease")
            return 0
        if a.cmd == "takeover":
            r = takeover(a.task, a.agent, a.minutes, a.session, a.branch, a.note)
            if isinstance(r, tuple):
                prev = r[1]
                print(f"TOOK OVER {a.task} from {prev['agent']}; resume branch: {prev.get('branch') or '(none recorded)'}")
                if prev.get("note"):
                    print(f"  their last note: {prev['note']}")
            else:
                print(f"CLAIMED {a.task} (it had no lease)")
            return 0
        if a.cmd in ("locks", "stale"):
            ls = all_leases()
            if a.cmd == "stale":
                ls = [l for l in ls if not l["live"]]
            if not ls:
                print("no leases" if a.cmd == "locks" else "no stale leases")
            for l in ls:
                print(f"{l['task']} {l['agent']} {'LIVE' if l['live'] else 'EXPIRED'} until {l['expires_at']}"
                      f" session={l.get('session') or '-'} branch={l.get('branch') or '-'} {l.get('note') or ''}".rstrip())
            return 0
        if a.cmd == "status":
            print(f"{'repo':28} {'milestone':12} todo doing blocked review done  %")
            for repo, ms, r, pct in status_rows():
                print(f"{repo:28} {ms:12} {r['todo']:4} {r['doing']:5} {r['blocked']:7} {r['review']:6} {r['done']:4} {pct:3}")
            return 0
        if a.cmd == "deps":
            print(json.dumps(deps(a.repo), indent=2))
            return 0
        if a.cmd == "recommend":
            recs = recommend(a.task)
            if not recs:
                print("no registered agent has every capability this task needs")
            for aid, s in recs:
                print(f"{aid}: {s}")
            return 0
        if a.cmd == "handoff":
            sys.stdout.write(handoff(a.repo, a.task, a.next, a.agent, with_checkpoint=bool(a.task),
                                     base_ref=a.base_ref))
            return 0
        if a.cmd == "checkpoint":
            r = checkpoint(a.task, a.agent, a.repo, a.session, a.level, a.tests, a.evidence, a.note,
                           a.base_ref, a.minutes)
            print(f"CHECKPOINT {a.task} {r['level']} {r['head']} branch={r['branch'] or '-'} "
                  f"pushed={'yes' if r['pushed'] else 'NO'} remote={r['remote_status']} dirty={len(r['dirty'])}")
            if r["fetched"] is False:
                print("  fetch FAILED: remote state is cached, not verified; recorded as local")
            return 0
        if a.cmd == "checkpoints":
            rows = checkpoints(a.task)
            if a.json:
                print(json.dumps(rows, indent=2))
            elif not rows:
                print(f"no checkpoints for {a.task}")
            for r in ([] if a.json else rows):
                print(f"{r['ts']} {r['level']:8} {r['head']} {r['agent']}/{r.get('session') or '-'} "
                      f"branch={r.get('branch') or '-'} {r.get('note') or ''}".rstrip())
            return 0
        if a.cmd == "bundle":
            m, recorded = bundle(a.task, a.agent, a.repo, a.out, a.session, a.base_ref, a.base, a.tests)
            out = a.out or f"{a.task}-{m['head'][:12]}.bundle"
            print(f"BUNDLE {os.path.abspath(out)}")
            print(f"  base {m['base']}\n  head {m['head']}\n  sha256 {m['sha256']} ({m['bytes']} bytes)")
            print(f"  manifest {os.path.abspath(out)}.json; hand BOTH files to the next session: "
                  f"nexus.py resume <bundle> --repo <clone>")
            if recorded:
                print("  recorded on the lease ref")
            else:
                print(f"  NOT recorded on the lease ref: {m.get('not_recorded', '?')}")
                print("  the manifest is the only record; keep it with the bundle")
            return 0
        if a.cmd == "resume":
            target, m = resume(a.bundle, a.repo, a.branch, a.manifest)
            print(f"RESUMED {m['task']} on branch {target} at {m['head']} (sha256 ok, base {m['base'][:12]} on origin)")
            print(f"  next: git checkout {target} && run the tests; then push and "
                  f"nexus.py checkpoint {m['task']} --agent <you>")
            return 0
        if a.cmd == "usage" and a.ucmd == "add":
            print(json.dumps(usage_add(a.agent, a.source, a.task, a.tokens_in, a.tokens_out, a.usd,
                                       a.actions_minutes, a.note)))
            return 0
        if a.cmd == "usage" and a.ucmd == "report":
            rep = usage_report()
            if not rep:
                print("usage ledger is empty")
            for (month, agent), v in sorted(rep.items()):
                print(f"{month} {agent:10} in={v['tokens_in']} out={v['tokens_out']} usd={v['usd']:.2f} "
                      f"actions_min={v['actions_minutes']} rows={v['rows']} (estimated: {v['estimated_rows']})")
            return 0
        if a.cmd == "outcome":
            cft = None if a.ci_first_try is None else a.ci_first_try == "yes"
            print(json.dumps(outcome_add(a.agent, a.task, a.result, cft, a.review_blockers,
                                         a.minutes, a.pr, a.note, a.model)))
            return 0
        if a.cmd == "route":
            r = route(a.job, a.task)
            if a.json:
                print(json.dumps(r, indent=2))
            else:
                print(f"ROUTE {r['job_type']}: {r['model']} effort={r['effort']} ({r['tier']})")
                print(f"  {r['why']}")
            return 0
        if a.cmd == "bench":
            b = bench_rows()
            if not b:
                print("no outcomes recorded yet")
            for agent, v in sorted(b.items()):
                pr = "n<3" if v["pass_rate"] is None else f"{v['pass_rate']:.0%}"
                ci = f"{v['ci_first']}/{v['ci_known']}" if v["ci_known"] else "-"
                print(f"{agent:10} tasks={v['tasks']} pass={v['pass']} pass_rate={pr} ci_first_try={ci} "
                      f"review_blockers={v['blockers']} usd_per_pass={v['usd_per_pass'] or '-'}")
            return 0
    except NexusError as e:
        print(f"ERROR {e}", file=sys.stderr)
        return 2
    return 1


if __name__ == "__main__":
    sys.exit(main())
