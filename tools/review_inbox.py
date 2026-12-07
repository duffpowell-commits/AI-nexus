"""Read-only Rush/WRR pilot. Project one independently identified candidate."""
import argparse
import json
import re
from urllib.parse import urlsplit

import nexus


NEXT = {"claimed": "Record exact-head successful build evidence.",
        "built": "Verify the artifact digest for this build.",
        "artifact verified": "Obtain independent reviewer ACK.",
        "reviewer ACK": "Record the independent verdict.",
        "verdict": "Obtain owner acceptance.", "accepted": None}
PILOT = {"Rush", "duffquest"}


def public_link(url, repo):
    if not isinstance(url, str):
        return False
    p = urlsplit(url)
    return (p.scheme == "https" and p.netloc == "github.com" and not p.query
            and p.path.startswith(f"/duffpowell-commits/{repo}/")
            and not any(part in {".", ".."} for part in p.path.split("/")))


def project(task, lease, checkpoints, receipts, head, now):
    repo = task["repo"]
    if repo not in PILOT or not re.fullmatch("[0-9a-f]{40}", head):
        raise ValueError("Need a pilot repository and full candidate commit.")
    report = dict(task=task["id"], head=head, state="unclaimed", artifact_sha256=None,
                  reviewer=None, timestamp=None, evidence=None, reason=None, verdict=None,
                  duplicates=[], stale=[], pending_action="Verify task ownership.")
    live = (lease and lease.get("task") == task["id"] and not lease.get("released")
            and nexus.parse_iso(lease["expires_at"]) > now)
    if live:
        report.update(state="claimed", timestamp=lease["claimed_at"], pending_action=NEXT["claimed"])
    builds = [c for c in checkpoints if c.get("task") == task["id"] and c.get("head") == head
              and c.get("level") == "ci-exact" and c.get("remote_head") == head
              and c.get("remote_status") == "verified" and c.get("pushed") and c.get("dirty") == []
              and public_link(c.get("evidence"), repo)]
    if not builds:
        return report
    build = max(builds, key=lambda c: nexus.parse_iso(c["ts"]))
    report.update(state="built", timestamp=build["ts"], evidence=build["evidence"], pending_action=NEXT["built"])

    def block(reason, action):
        report.update(state="blocked", reason=reason, pending_action=action)
        return report

    seen = {}
    for r in receipts:
        if r.get("task") != task["id"]:
            continue
        if r.get("head") != head:
            report["stale"].append(r.get("id"))
            continue
        rid = r.get("id")
        if not isinstance(rid, str) or not rid:
            return block("Missing receipt ID.", "Repair receipt provenance.")
        if rid in seen:
            if seen[rid] != r:
                return block("Conflicting receipt ID: " + rid, "Reconcile the conflicting source receipts.")
            report["duplicates"].append(rid)
        seen[rid] = r
    try:
        ordered = sorted(seen.values(), key=lambda r: (nexus.parse_iso(r["ts"]), r["id"]))
    except (ValueError, TypeError, KeyError):
        return block("Missing or invalid UTC receipt timestamp.", "Reconcile receipt timestamps.")
    applied = {}
    hold = None
    build_time = nexus.parse_iso(build["ts"])
    for r in ordered:
        if nexus.parse_iso(r["ts"]) < build_time:
            return block("Receipt predates the exact build checkpoint: " + r["id"],
                         "Reconcile the receipt against the current build.")
        kind, actor, digest = r.get("kind"), r.get("actor"), r.get("artifact_sha256")
        valid_actor = isinstance(actor, str) and bool(actor.strip()) and actor == actor.strip()
        valid_digest = isinstance(digest, str) and re.fullmatch("[0-9a-f]{64}", digest)
        if not valid_actor or not valid_digest or not public_link(r.get("evidence"), repo):
            return block("Missing public evidence, identity or artifact SHA-256.", "Verify the incomplete receipt.")
        if report["artifact_sha256"] and digest != report["artifact_sha256"]:
            return block("Artifact digest mismatch.", "Reconcile the artifact against the exact build.")
        key = (kind, r["evidence"])
        payload = {k: v for k, v in r.items() if k != "id"}
        if key in applied:
            if applied[key] != payload:
                return block("Conflicting source receipt.", "Reconcile the conflicting source receipts.")
            report["duplicates"].append(r["id"])
            continue
        applied[key] = payload
        state = report["state"]
        if hold:
            if kind == "resolved" and actor == "Duff" and r.get("resolves") == hold["id"] and digest == hold["artifact_sha256"]:
                hold = None
                report.update(timestamp=r["ts"], evidence=r["evidence"])
                continue
            return block(hold["reason"], "Reconcile receipts recorded during the approval block.")
        if kind == "blocked" and r.get("reason"):
            report.update(timestamp=r["ts"], evidence=r["evidence"])
            hold = r
            continue
        if kind == "artifact verified" and state == "built":
            report["artifact_sha256"] = digest
        elif kind == "reviewer ACK" and state == "artifact verified" and actor.casefold() != build["agent"].casefold():
            report["reviewer"] = actor
        elif kind == "verdict" and state == "reviewer ACK" and actor == report["reviewer"] and r.get("result") in {"PASS", "FAIL", "HOLD"}:
            report["verdict"] = r["result"]
        elif kind == "accepted" and state == "verdict" and report["verdict"] == "PASS" and actor == "Duff":
            pass
        else:
            return block("Unreconciled receipt: " + r["id"], "Reconcile the missing or unauthorized review step.")
        report.update(state=kind, timestamp=r["ts"], evidence=r["evidence"], pending_action=NEXT[kind])
        if kind == "verdict" and report["verdict"] != "PASS":
            return block("Independent verdict: " + report["verdict"], "Address the independent verdict.")
    if hold:
        return block(hold["reason"], "Resolve the recorded block with its owner.")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("task")
    parser.add_argument("head", help="Full current candidate SHA from its PR.")
    parser.add_argument("--receipts", type=argparse.FileType("r", encoding="utf-8"),
                        help="Use reviewed JSONL metadata instead of the pilot receipt ledger.")
    args = parser.parse_args()
    task = next((t for t in nexus.load_json("studio/tasks.json")["tasks"] if t["id"] == args.task), None)
    if not task or task["repo"] not in PILOT:
        parser.error("Select a registered Rush or duffquest task.")
    ref = nexus.remote_locks().get(args.task)
    lease = nexus.read_lease(args.task, ref) if ref else None
    rows = nexus.read_checkpoints_text(ref).splitlines() if ref else []
    if args.receipts:
        with args.receipts as source:
            receipts = [json.loads(line) for line in source if line.strip()]
    else:
        receipts = nexus.load_jsonl("ledger/review_receipts.jsonl")
    print(json.dumps(project(task, lease, [json.loads(line) for line in rows if line.strip()],
                             receipts, args.head, nexus.now()), indent=2))


if __name__ == "__main__":
    main()
