"""Render one offline Rush/WRR snapshot from explicitly pinned Git objects."""
import sys
sys.dont_write_bytecode = True  # A read must leave a fresh checkout untouched.

import argparse
from collections import defaultdict
import json
import os
import re
import subprocess

import review_inbox
from nexus import parse_iso


LIMIT = 4096
SHA = re.compile(r"[0-9a-f]{40}")
DECISION_PREFIX = "NEXUS-DECISION "


def local_object(directory, *args):
    return subprocess.run(
        ["git", "--no-replace-objects", "-C", directory, "cat-file", *args],
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "GIT_ALLOW_PROTOCOL": ""},
        capture_output=True, check=False,
    )


class MissingCandidate(ValueError):
    pass


def blob(directory, revision, path):
    if not SHA.fullmatch(revision):
        raise ValueError("Expected a full revision")
    result = local_object(directory, "blob", revision + "^{commit}:" + path)
    return result.stdout.decode("utf-8") if result.returncode == 0 else None


def require_origin(directory, repo):
    result = subprocess.run(["git", "-C", directory, "config", "--local", "--get", "remote.origin.url"],
                            capture_output=True, text=True, check=False)
    origins = (f"https://github.com/duffpowell-commits/{repo}", f"git@github.com:duffpowell-commits/{repo}")
    if result.stdout.strip().removesuffix(".git") not in origins:
        raise ValueError("Unexpected snapshot repository")


def records(raw):
    return [json.loads(line) for line in raw.splitlines()
            if line.strip() and not line.lstrip().startswith("//")]


def decision_lines(raw, source, project, task, as_of):
    """Only explicitly structured, scoped decisions can establish a current value."""
    groups = defaultdict(list)
    for number, line in enumerate((raw or "").splitlines(), 1):
        if line.startswith(DECISION_PREFIX):
            row = json.loads(line[len(DECISION_PREFIX):])
            if (row["repo"], row["task"]) == (project, task):
                groups[row["topic"]].append((row, f"{source}#L{number}"))
    essential, optional = [], []
    if not groups:
        essential.append(f"Unknown decisions | no scoped structured record | {source}")
    for topic, entries in sorted(groups.items()):
        chain = {}
        invalid = False
        for row, cite in entries:
            if not row.get("ts"):
                invalid = True
                continue
            date = parse_iso(row["ts"])
            if date > as_of:
                continue
            identifier = row["id"]
            if (identifier in chain or not identifier or not row["value"]
                    or (row.get("expires") and parse_iso(row["expires"]) <= date)):
                invalid = True
            chain[identifier] = (row, date, cite)
        replaced = set()
        for row, date, _ in chain.values():
            parent = row.get("supersedes")
            if parent is not None:
                if parent not in chain or chain[parent][1] >= date:
                    invalid = True
                replaced.add(parent)
        active = [(row, cite) for key, (row, _, cite) in chain.items()
                  if key not in replaced and
                  (not row.get("expires") or as_of < parse_iso(row["expires"]))]
        if invalid or len(active) != 1:
            state = "Conflict" if len(active) > 1 and not invalid else "Unknown"
            cites = ", ".join(cite for _, cite in entries)
            essential.append(f"{state} decision | {topic} | {cites}")
        else:
            row, cite = active[0]
            optional.append("Decision claim (candidate-authored source; attribution unverified; "
                            f"owner authorization unverified) | {topic} | {row['value']} | {row['ts']} | {cite}")
    return essential, optional


def bounded(essential, optional):
    lines = list(essential)
    for index, item in enumerate(optional):
        reserve = [f"Omitted whole entries: {len(optional) - index - 1}"] if index + 1 < len(optional) else []
        if len(("\n".join(lines + [item] + reserve) + "\n").encode()) > LIMIT:
            lines.append(f"Omitted whole entries: {len(optional) - index}")
            break
        lines.append(item)
    if any(not line.isprintable() for line in lines):
        raise ValueError("Control character in packet")
    packet = "\n".join(lines) + "\n"
    if len(packet.encode()) > LIMIT:
        raise ValueError("Essential evidence exceeds budget")
    return packet


def packet(args):
    now = parse_iso(args.as_of)
    require_origin(args.nexus_dir, "AI-nexus")
    source = args.nexus_rev + ":studio/tasks.json"
    registry = json.loads(blob(args.nexus_dir, args.nexus_rev, "studio/tasks.json") or "{}")
    task = next((t for t in registry["tasks"] if t["id"] == args.task), None)
    if not task or task["repo"] != args.project or args.project not in review_inbox.PILOT:
        raise ValueError("Unregistered project/task combination")
    if not SHA.fullmatch(args.head):
        raise ValueError("Expected full candidate SHA")
    require_origin(args.project_dir, args.project)
    candidate = local_object(args.project_dir, "-t", args.head)
    if candidate.returncode or candidate.stdout.strip() != b"commit":
        raise MissingCandidate
    essential = [f"{args.project} {args.task} {args.head} | snapshot {args.as_of}"]
    optional = []
    for directory, rev, path in [(args.project_dir, args.head, "AGENTS.md"),
                                 (args.project_dir, args.head, "CLAUDE.md"),
                                 (args.project_dir, args.head, "QUEUE.md"),
                                 (args.nexus_dir, args.nexus_rev, "PROTOCOL.md")]:
        prefix = "Rule source" if blob(directory, rev, path) is not None else "Unknown rule source"
        essential.append(f"{prefix} | {rev}:{path}")
    decision_path = "docs/DECISIONS.md"
    issues, decisions = decision_lines(blob(args.project_dir, args.head, decision_path),
                                       args.head + ":" + decision_path, args.project, args.task, now)
    essential.extend(issues)
    receipt_path = "ledger/review_receipts.jsonl"
    raw = blob(args.nexus_dir, args.nexus_rev, receipt_path)
    lock = blob(args.nexus_dir, args.lock_rev, "lease.json") if args.lock_rev else None
    checkpoints = blob(args.nexus_dir, args.lock_rev, "checkpoints.jsonl") if args.lock_rev else None
    lease = json.loads(lock) if lock else {}
    citation = f"{args.nexus_rev}:{receipt_path}; {args.lock_rev or 'unknown lock'}:[lease.json, checkpoints.jsonl]"
    if raw is None or checkpoints is None or lease.get("task") != args.task:
        essential.append(f"Unknown review | missing receipt or scoped lock snapshot | {citation}")
    else:
        def applicable(rows):
            return [r for r in rows if r.get("task") == args.task and r.get("head") == args.head
                    and parse_iso(r["ts"]) <= now]
        live = lease if parse_iso(lease["claimed_at"]) <= now else None
        report = review_inbox.project(task, live, applicable(records(checkpoints)), applicable(records(raw)),
                                      args.head, now)
        essential.append(f"Review | {report['state']} | {report['timestamp'] or 'event date unknown'} | {citation}")
        if report["evidence"]:
            essential.append(f"Evidence | {report['evidence']}")
        else:
            essential.append("Unknown | exact-head build evidence missing")
        for field in ("artifact_sha256", "reviewer", "verdict", "reason", "pending_action"):
            if report[field]:
                essential.append(f"{field} | {report[field]}")
        essential.append("CLI cannot authenticate receipt attribution; acceptance grants no release authority.")
    optional.extend(f"Criterion | {item} | event date unknown | {source}#{args.task}" for item in task["done_when"])
    return bounded(essential, optional + decisions)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=sorted(review_inbox.PILOT))
    parser.add_argument("task")
    parser.add_argument("head")
    for name in ("nexus-dir", "project-dir", "nexus-rev", "as-of"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--lock-rev")
    try:
        result = packet(parser.parse_args())
    except MissingCandidate:
        print("Unknown | candidate commit unavailable in the pinned project clone.")
        return 1
    except (KeyError, TypeError, ValueError, AttributeError, OSError):
        print("Unknown | invalid or unavailable pinned evidence, or essential citations exceed 4096 bytes.")
        return 1
    sys.stdout.buffer.write(result.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
