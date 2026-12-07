import datetime as dt
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from review_inbox import project


class ReviewInboxTest(unittest.TestCase):
    def setUp(self):
        self.head = "a" * 40
        self.task = {"id": "T-example", "repo": "Rush"}
        self.url = "https://github.com/duffpowell-commits/Rush/"
        self.now = dt.datetime(2026, 12, 7, tzinfo=dt.timezone.utc)
        self.lease = dict(task="T-example", claimed_at="2026-12-06T00:00:00Z",
                          expires_at="2026-12-08T00:00:00Z")
        self.build = dict(task="T-example", head=self.head, level="ci-exact", agent="builder",
                          remote_head=self.head, remote_status="verified", pushed=True, dirty=[],
                          evidence=self.url+"actions/runs/1", ts="2026-12-06T01:00:00Z")
        self.rows = []
        for i,(kind,actor) in enumerate([("artifact verified","builder"),("reviewer ACK","reader"),
                                         ("verdict","reader"),("accepted","Duff")], 1):
            self.rows.append(dict(task=self.task["id"], head=self.head, artifact_sha256="b"*64,
                                  actor=actor, id=str(i), ts=f"2026-12-06T02:00:0{i}Z",
                                  kind=kind, evidence=self.url+f"issues/1#issuecomment-{i}"))
        self.rows[2]["result"] = "PASS"

    def view(self, rows):
        return project(self.task,self.lease,[self.build],rows,self.head,self.now)

    def test_missing_evidence(self):
        self.rows[0].pop("evidence")
        self.assertEqual(self.view(self.rows)["state"], "blocked")

    def test_stale_head(self):
        self.rows[0]["head"] = "c"*40
        v=self.view(self.rows[:1])
        self.assertEqual((v["state"],v["stale"]),("built",["1"]))

    def test_duplicate_and_conflict(self):
        first=self.rows[0]
        v=self.view([first,first,dict(first,id="copy"),*self.rows[1:]])
        self.assertEqual((v["state"],v["duplicates"]),("accepted",["1","copy"]))
        self.assertEqual(self.view([first,dict(first,artifact_sha256="c"*64)])["state"],"blocked")

    def test_interrupted_then_reconciled(self):
        self.assertEqual(self.view(self.rows[:1])["pending_action"],"Obtain independent reviewer ACK.")
        self.assertEqual(self.view([self.rows[0],self.rows[2]])["state"],"blocked")
        self.assertEqual(self.view(list(reversed(self.rows)))["state"],"accepted")

    def test_approval_hold_and_resolution(self):
        hold=dict(self.rows[3], kind="blocked",reason="Owner approval outstanding")
        self.assertEqual(self.view(self.rows[:3]+[hold])["reason"],hold["reason"])
        resolution=dict(hold,id="5",kind="resolved",resolves="4",ts="2026-12-06T02:00:05Z")
        self.assertEqual(self.view(self.rows[:3]+[hold,resolution])["state"],"verdict")
        self.rows[3]["actor"]="builder"
        self.assertEqual(self.view(self.rows)["state"],"blocked")

    def test_missing_build_and_closed_lease(self):
        self.build["evidence"]=""
        self.assertEqual(self.view([])["state"],"claimed")
        self.lease["released"]=True
        self.assertEqual(self.view([])["state"],"unclaimed")

    def test_mismatch_or_self_review(self):
        self.rows[1]["actor"]="Builder"
        self.assertEqual(self.view(self.rows)["state"],"blocked")
        self.rows[1]["actor"]="reader"
        self.rows[1]["artifact_sha256"]="d"*64
        self.assertEqual(self.view(self.rows)["state"],"blocked")

    def test_receipts_cannot_predate_latest_exact_build(self):
        for row in self.rows:
            with self.subTest(kind=row["kind"]):
                early = dict(row, ts="2026-12-06T00:59:59Z")
                result = self.view([early])
                self.assertEqual(result["state"], "blocked")
                self.assertIn("predates", result["reason"])
        self.rows[0]["ts"] = self.build["ts"]
        self.assertEqual(self.view(self.rows)["state"], "accepted")

    def test_invalid_actor_and_digest_are_blocked(self):
        for field, values in [
            ("actor", [42, {}, [], None, "", "  ", " reader", "reader\t"]),
            ("artifact_sha256", [42, {}, [], None, "", " ", "b"*64+" ", "b "*32]),
        ]:
            for value in values:
                with self.subTest(field=field, value=value):
                    receipt = dict(self.rows[1], **{field: value})
                    self.assertEqual(self.view([self.rows[0], receipt])["state"], "blocked")
