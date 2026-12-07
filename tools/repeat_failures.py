"""Advisory, offline repeat-failure report over reviewed public receipts."""
import sys
sys.dont_write_bytecode = True

import argparse
from collections import Counter, defaultdict
import json
import re
from pathlib import Path

import nexus
from review_inbox import PILOT, public_link

LIMIT = 4096
SHA = re.compile(r"[0-9a-f]{40}")
UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
IDENT = re.compile(r"[A-Za-z0-9_.:-]{1,80}")
OPERATIONS = {"approval_delivery", "artifact_delivery", "review_delivery", "build_verification"}
REASONS = {"timeout", "permission", "unavailable", "missing_evidence", "other"}
OUTCOMES = {"expired", "denied", "pending", "failed", "progress", "accepted"}
REPEATED = {"expired", "failed"}


def timestamp(value):
    if not isinstance(value, str) or not UTC.fullmatch(value):
        raise ValueError("UTC timestamp required")
    return nexus.parse_iso(value)


def key_string(value):
    return isinstance(value, str) and IDENT.fullmatch(value) is not None


def project(task, head, rows, as_of):
    """The caller independently verifies sources and any reported state change."""
    now = timestamp(as_of)
    if task["repo"] not in PILOT or not SHA.fullmatch(head):
        raise ValueError("Registered pilot task and full candidate SHA required")
    report = dict(task=task["id"], head=head, as_of=as_of, state="unknown",
                  duplicates=0, missing=0, stale=0, verified_changes=0,
                  outcomes={k: 0 for k in sorted(OUTCOMES)}, incidents=[],
                  authority="Advisory only; source attribution and material changes require independent verification. Never retry, approve or suppress an approval.")
    seen = {}
    attempts = {}
    ordered = []
    for row in sorted(rows, key=lambda r: json.dumps(r, sort_keys=True, ensure_ascii=False)):
        if not isinstance(row, dict):
            report["missing"] += 1
            continue
        if row.get("task") != task["id"]:
            continue
        candidate = row.get("head")
        if not isinstance(candidate, str) or not SHA.fullmatch(candidate):
            report["missing"] += 1
            continue
        if candidate != head:
            report["stale"] += 1
            continue
        rid, aid, op = row.get("id"), row.get("attempt_id"), row.get("operation")
        reason, outcome = row.get("failure_reason"), row.get("attempt_outcome")
        if not all(key_string(v) for v in (rid, aid)) or op not in OPERATIONS or reason not in REASONS or outcome not in OUTCOMES or not public_link(row.get("evidence"), task["repo"]):
            report["missing"] += 1
            continue
        try:
            time = timestamp(row.get("ts"))
        except (TypeError, ValueError):
            report["missing"] += 1
            continue
        if time > now:
            continue
        if rid in seen:
            if seen[rid] != row:
                report["state"] = "conflict"
                return report
            report["duplicates"] += 1
            continue
        seen[rid] = row
        payload = {k: v for k, v in row.items() if k != "id"}
        if aid in attempts:
            if attempts[aid] != payload:
                report["state"] = "conflict"
                return report
            report["duplicates"] += 1
            continue
        attempts[aid] = payload
        ordered.append((time, rid, row))
    if not ordered or report["missing"]:
        return report
    groups = defaultdict(list)
    for time, rid, row in sorted(ordered):
        outcome, op = row["attempt_outcome"], row["operation"]
        report["outcomes"][outcome] += 1
        if outcome in {"progress", "accepted"}:
            if row.get("verified_change") is True:
                report["verified_changes"] += 1
                for group in list(groups):
                    if group[0] == op:
                        del groups[group]
            continue
        if outcome in REPEATED:
            groups[(op, row["failure_reason"])].append((time, rid, outcome))
    for (op, reason), values in sorted(groups.items()):
        if len(values) >= 2:
            action = ("Reconcile the existing approval receipt and checkpoint one pending action; "
                      "do not reissue or treat expiry as consent.") if op == "approval_delivery" else (
                      "Reconcile source receipts and checkpoint the unchanged blocker; "
                      "do not retry without verified material change.")
            report["incidents"].append(dict(operation=op, reason=reason, outcomes=dict(Counter(v[2] for v in values)),
                 attempts=len(values), first_receipt=values[0][1], last_receipt=values[-1][1],
                 next_action=action))
    report["state"] = "incident" if report["incidents"] else "no repeated failure"
    return report


def render(report):
    text = json.dumps(report, sort_keys=True, ensure_ascii=False, separators=(",", ":")) + "\n"
    if len(text.encode("utf-8")) > LIMIT:
        return '{"state":"unknown","reason":"Essential incident evidence exceeds 4096 bytes; narrow the input."}\n'
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("head")
    parser.add_argument("--as-of", required=True)
    parser.add_argument("--receipts", type=Path, required=True,
                        help="Existing reviewed public JSONL metadata or a synthetic fixture.")
    args = parser.parse_args()
    try:
        task = next(t for t in nexus.load_json("studio/tasks.json")["tasks"] if t["id"] == args.task)
        with args.receipts.open(encoding="utf-8") as source:
            rows = [json.loads(line) for line in source if line.strip() and not line.lstrip().startswith("//")]
        result = project(task, args.head, rows, args.as_of)
    except (KeyError, TypeError, ValueError, OSError, StopIteration):
        print('{"state":"unknown","reason":"Invalid or unavailable reviewed receipt metadata."}')
        return 1
    packet = render(result)
    print(packet, end="")
    return 0 if json.loads(packet)["state"] in {"incident", "no repeated failure"} else 1


if __name__ == "__main__":
    sys.exit(main())
