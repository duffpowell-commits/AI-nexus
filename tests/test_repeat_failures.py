import json
from pathlib import Path
import subprocess
import sys
import tempfile
import os
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import repeat_failures as rf

HEAD = "a" * 40
TASK = {"id": "T-example", "repo": "Rush"}
DATE = "2026-12-07T12:00:00Z"

def row(i, outcome="expired", **kw):
    return dict(id=f"receipt-{i}", attempt_id=f"attempt-{i}", task=TASK["id"],
                head=HEAD, operation="approval_delivery", failure_reason="timeout",
                attempt_outcome=outcome, ts=f"2026-12-07T10:{i:02}:00Z",
                evidence=f"https://github.com/duffpowell-commits/Rush/pull/1#issuecomment-{i}",
                **kw)


class RepeatFailureTests(unittest.TestCase):
    def project(self, rows):
        return rf.project(TASK, HEAD, rows, DATE)

    def test_five_expired_attempts_grouped_once(self):
        data = [row(i) for i in range(1, 6)]
        out = self.project(data + [data[0]])
        self.assertEqual(out["state"], "incident")
        self.assertEqual(out["incidents"][0]["attempts"], 5)
        self.assertEqual(len(out["incidents"]), 1)
        self.assertEqual(out["duplicates"], 1)
        self.assertIn("Reconcile", out["incidents"][0]["next_action"])

    def test_mixed_failure_outcomes_form_one_incident(self):
        data = [row(1), row(2, "failed"), row(3), row(4, "failed")]
        for rows in (data, list(reversed(data))):
            out = self.project(rows)
            self.assertEqual(out["state"], "incident")
            self.assertEqual(len(out["incidents"]), 1)
            self.assertEqual(out["incidents"][0]["attempts"], 4)
            self.assertEqual(out["incidents"][0]["outcomes"], {"expired": 2, "failed": 2})

    def test_missing_or_invalid_candidate_is_unknown(self):
        for head_value in (None, "", "invalid"):
            data = [row(1), dict(row(2), head=head_value)]
            for rows in (data, list(reversed(data))):
                out = self.project(rows)
                self.assertEqual(out["state"], "unknown")
                self.assertEqual(out["missing"], 1)
                self.assertEqual(out["stale"], 0)

    def test_new_head_and_productive_repair(self):
        first = row(1, "failed")
        fixed = dict(row(2, "progress"), head="b" * 40)
        self.assertEqual(self.project([first, fixed])["state"], "no repeated failure")
        self.assertEqual(self.project([dict(first, head="b" * 40)])["state"], "unknown")
        data = [row(1), row(2), row(3, "progress", verified_change=True), row(4)]
        out = self.project(data)
        self.assertEqual(out["state"], "no repeated failure")
        self.assertEqual(out["verified_changes"], 1)

    def test_denied_pending_not_expired_and_unknown_evidence(self):
        out = self.project([row(1), row(2, "denied"), row(3, "pending")])
        self.assertEqual(out["state"], "no repeated failure")
        self.assertEqual(out["outcomes"]["denied"], 1)
        self.assertEqual(out["outcomes"]["pending"], 1)
        self.assertEqual(self.project([{"task": TASK["id"], "head": HEAD, "kind": "blocked"}])["state"], "unknown")
        bad = dict(row(1), evidence="https://example.com/a")
        self.assertEqual(self.project([bad])["state"], "unknown")

    def test_conflict_duplicates_and_unverified_change(self):
        one = row(1)
        self.assertEqual(self.project([one, dict(one, attempt_outcome="denied")])["state"], "conflict")
        distinct_receipt = dict(one, id="duplicate-source")
        self.assertEqual(self.project([one, distinct_receipt])["state"], "no repeated failure")
        self.assertEqual(self.project([row(1), row(2), row(3, "progress")])["state"], "incident")

    def test_cli_reads_existing_fixture_only(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "receipts.jsonl"
            values = [dict(row(i), task="T-043") for i in range(1, 6)]
            path.write_text("\n".join(json.dumps(v) for v in values))
            initial = path.read_bytes()
            root = Path(__file__).resolve().parents[1]
            cmd = [sys.executable, root / "tools/repeat_failures.py", "T-043", HEAD,
                   "--as-of", DATE, "--receipts", path]
            result = subprocess.run(cmd, cwd=root, capture_output=True, env={**os.environ, "GIT_ALLOW_PROTOCOL": ""})
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stderr, b"")
            self.assertEqual(json.loads(result.stdout)["incidents"][0]["attempts"], 5)
            self.assertEqual(path.read_bytes(), initial)

    def test_bounded_deterministic_output(self):
        data = [row(i) for i in range(1, 20)]
        self.assertEqual(rf.render(self.project(data)), rf.render(self.project(list(reversed(data)))))
        self.assertLessEqual(len(rf.render(self.project(data)).encode()), 4096)


if __name__ == "__main__":
    unittest.main()
