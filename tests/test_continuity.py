"""C1 Recoverable work: session-scoped leases, checkpoints on the lease ref, bundle/resume.

Stdlib unittest; local bare repos only, never GitHub (except the fake `gh` script below).
"""
import hashlib
import json
import os
import shutil
import stat
import subprocess
import tempfile
import unittest

from test_nexus import Sandbox, nexus, sh, task, write

GIT_ID = ["-c", "user.name=t", "-c", "user.email=t@t"]


def git_out(*args, cwd):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


class Project:
    """A game-repo stand-in: a bare origin with `main`, and a working clone on a feature branch."""

    def __init__(self, base):
        self.base = base
        self.origin = os.path.join(base, "proj.git")
        sh("git", "init", "--quiet", "--bare", "-b", "main", self.origin, cwd=base)
        seed = os.path.join(base, "seed")
        sh("git", "init", "--quiet", "-b", "main", seed, cwd=base)
        write(os.path.join(seed, "a.txt"), "a\n")
        sh("git", "add", "a.txt", cwd=seed)
        sh("git", *GIT_ID, "commit", "-qm", "base", cwd=seed)
        sh("git", "remote", "add", "origin", self.origin, cwd=seed)
        sh("git", "push", "-q", "origin", "main", cwd=seed)
        self.main_sha = git_out("rev-parse", "HEAD", cwd=seed)
        self.work = self.clone("proj-work")
        sh("git", "checkout", "-q", "-b", "feat/x", cwd=self.work)

    def clone(self, name):
        d = os.path.join(self.base, name)
        sh("git", "clone", "-q", self.origin, d, cwd=self.base)
        return d

    def commit(self, name, body="x\n"):
        write(os.path.join(self.work, name), body)
        sh("git", "add", name, cwd=self.work)
        sh("git", *GIT_ID, "commit", "-qm", f"add {name}", cwd=self.work)
        return git_out("rev-parse", "HEAD", cwd=self.work)

    def push(self):
        sh("git", "push", "-q", "-u", "origin", "feat/x", cwd=self.work)


class SessionLeases(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()
        self.sb.tasks([task("T-001"), task("T-002")])

    def tearDown(self):
        self.sb.close()

    def test_second_session_of_same_agent_is_refused(self):
        nexus.claim("T-001", "claude", session="A")
        with self.assertRaisesRegex(nexus.NexusError, "session A"):
            nexus.heartbeat("T-001", "claude", session="B")
        with self.assertRaisesRegex(nexus.NexusError, "session A"):
            nexus.release("T-001", "claude", session="B")
        nexus.heartbeat("T-001", "claude", session="A", note="mine")
        self.assertEqual(nexus.all_leases()[0]["note"], "mine")

    def test_resuming_a_dead_workspace_with_its_session_id_works(self):
        nexus.claim("T-001", "claude", session="dead-1")
        nexus.heartbeat("T-001", "claude", session="dead-1", note="resumed by new workspace")
        self.assertTrue(nexus.release("T-001", "claude", session="dead-1"))

    def test_session_is_generated_once_per_clone(self):
        os.environ.pop("NEXUS_SESSION", None)
        a = nexus.session_id()
        self.assertTrue(a)
        self.assertEqual(nexus.session_id(), a)
        self.assertEqual(nexus.session_id("explicit"), "explicit")

    def test_old_lease_without_session_still_checks_agent_only(self):
        lease = nexus.make_lease("T-001", "claude", 60)
        lease["session"] = ""
        sha = nexus._lease_commit(lease)
        nexus._push(f"{sha}:{nexus.LOCK_PREFIX}T-001")
        nexus.heartbeat("T-001", "claude", session="whatever")
        with self.assertRaisesRegex(nexus.NexusError, "not codex"):
            nexus.heartbeat("T-001", "codex", session="whatever")


class Checkpoints(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()
        self.sb.tasks([task("T-001")])
        self.p = Project(self.sb.dir)
        nexus.claim("T-001", "claude", session="S", branch="feat/x")

    def tearDown(self):
        self.sb.close()

    def test_pushed_checkpoint_records_full_shas(self):
        head = self.p.commit("b.txt")
        self.p.push()
        row = nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S", tests=["OK"])
        self.assertEqual(row["level"], "pushed")
        self.assertEqual(row["head"], head)
        self.assertEqual(len(row["head"]), 40)
        self.assertEqual(row["remote_head"], head)
        self.assertEqual(row["base"], self.p.main_sha)
        self.assertTrue(row["pushed"])
        self.assertEqual(row["remote_status"], "verified")
        self.assertEqual(row["tests"], ["OK"])

    def test_unpushed_work_is_local_and_cannot_claim_more(self):
        self.p.commit("b.txt")
        row = nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S")
        self.assertEqual(row["level"], "local")
        self.assertFalse(row["pushed"])
        with self.assertRaisesRegex(nexus.NexusError, "pushed and clean"):
            nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S", level="ci-exact",
                             evidence="https://example.invalid/run/1")

    def test_ci_level_needs_evidence(self):
        self.p.commit("b.txt")
        self.p.push()
        with self.assertRaisesRegex(nexus.NexusError, "evidence"):
            nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S", level="ci-exact")
        row = nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S", level="ci-exact",
                               evidence="https://example.invalid/run/1")
        self.assertEqual(row["level"], "ci-exact")

    def test_other_session_cannot_checkpoint(self):
        with self.assertRaisesRegex(nexus.NexusError, "session S"):
            nexus.checkpoint("T-001", "claude", repo=self.p.work, session="X")

    def test_checkpoints_survive_losing_the_clone_and_heartbeats(self):
        head = self.p.commit("b.txt")
        self.p.push()
        nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S", note="first")
        nexus.heartbeat("T-001", "claude", session="S")
        shutil.rmtree(self.p.work)
        rows = nexus.checkpoints("T-001")
        self.assertEqual([(r["head"], r["note"]) for r in rows], [(head, "first")])

    def test_failed_fetch_never_reports_a_cached_remote_as_pushed(self):
        head = self.p.commit("b.txt")
        self.p.push()  # origin/feat/x == head, but only in the local cache from now on
        sh("git", "remote", "set-url", "origin", "/nonexistent/remote.git", cwd=self.p.work)
        row = nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S")
        self.assertFalse(row["fetched"])
        self.assertEqual(row["remote_status"], "cached")
        self.assertEqual(row["remote_head"], head)  # still shown, labelled cached
        self.assertFalse(row["pushed"])
        self.assertEqual(row["level"], "local")
        with self.assertRaisesRegex(nexus.NexusError, "verified"):
            nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S", level="pushed")
        out = nexus.handoff(self.p.work)
        self.assertIn("Fetch FAILED", out)
        self.assertIn("cached", out)

    def test_remote_branch_deleted_after_push_is_not_pushed(self):
        head = self.p.commit("b.txt")
        self.p.push()
        other = self.p.clone("proj-deleter")
        sh("git", "push", "-q", "origin", "--delete", "feat/x", cwd=other)
        # A plain fetch (no prune) succeeds and keeps the stale origin/feat/x == head.
        row = nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S")
        self.assertTrue(row["fetched"])
        self.assertEqual(row["cached_remote_head"], head)
        self.assertEqual(row["remote_status"], "missing")
        self.assertEqual(row["remote_head"], "")
        self.assertFalse(row["pushed"])
        self.assertEqual(row["level"], "local")
        self.assertIn("missing on origin", nexus.handoff(self.p.work))

    def test_narrow_fetch_config_cannot_hide_a_moved_remote_branch(self):
        head = self.p.commit("b.txt")
        self.p.push()
        sh("git", "config", "remote.origin.fetch", "+refs/heads/main:refs/remotes/origin/main", cwd=self.p.work)
        other = self.p.clone("proj-mover")
        sh("git", "checkout", "-q", "feat/x", cwd=other)
        write(os.path.join(other, "z.txt"), "z")
        sh("git", "add", "z.txt", cwd=other)
        sh("git", *GIT_ID, "commit", "-qm", "moved", cwd=other)
        sh("git", "push", "-q", "origin", "feat/x", cwd=other)
        moved = git_out("rev-parse", "HEAD", cwd=other)
        row = nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S")
        self.assertTrue(row["fetched"])
        self.assertEqual(row["cached_remote_head"], head)  # the stale local copy
        self.assertEqual(row["remote_head"], moved)        # what origin really has
        self.assertEqual(row["remote_status"], "verified")
        self.assertFalse(row["pushed"])
        with self.assertRaisesRegex(nexus.NexusError, "pushed and clean"):
            nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S", level="pushed")
        out = nexus.handoff(self.p.work)
        self.assertIn("!= HEAD (verified on origin)", out)
        self.assertIn("NOT HEAD", out)

    def test_credentials_never_land_in_a_checkpoint(self):
        sh("git", "remote", "set-url", "--push", "origin", self.p.origin, cwd=self.p.work)
        sh("git", "config", "remote.origin.url", "https://user:tok123@example.invalid/x.git", cwd=self.p.work)
        row = nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S", fetch=False)
        self.assertNotIn("tok123", json.dumps(row))
        self.assertIn("example.invalid/x.git", row["repo"])

    def test_handoff_shows_full_sha_and_latest_checkpoint(self):
        head = self.p.commit("b.txt")
        self.p.push()
        nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S")
        self.p.commit("c.txt")  # local only
        out = nexus.handoff(self.p.work, task="T-001", agent="claude", with_checkpoint=True)
        self.assertIn(git_out("rev-parse", "HEAD", cwd=self.p.work), out)
        self.assertIn(f"Base `origin/main`: `{self.p.main_sha}`", out)
        self.assertIn(f"Last checkpoint: pushed `{head}`", out)
        self.assertIn("LOCAL ONLY", out)


class ReleasedLeases(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()
        self.sb.tasks([task("T-001")])
        self.p = Project(self.sb.dir)
        nexus.claim("T-001", "claude", session="S", branch="feat/x")
        self.head = self.p.commit("b.txt")
        self.p.push()
        nexus.checkpoint("T-001", "claude", repo=self.p.work, session="S", note="before release")
        self.assertTrue(nexus.release("T-001", "claude", session="S"))

    def tearDown(self):
        self.sb.close()

    def test_heartbeat_cannot_revive_a_released_lease(self):
        with self.assertRaisesRegex(nexus.NexusError, "released"):
            nexus.heartbeat("T-001", "claude", session="S")
        nexus.claim("T-001", "codex", session="C")  # still free for anyone

    def test_new_claim_after_release_keeps_checkpoints(self):
        nexus.claim("T-001", "codex", session="C")
        self.assertEqual([r["note"] for r in nexus.checkpoints("T-001")], ["before release"])
        nexus.checkpoint("T-001", "codex", repo=self.p.work, session="C", note="after")
        self.assertEqual([r["note"] for r in nexus.checkpoints("T-001")], ["before release", "after"])

    def test_takeover_after_release_keeps_checkpoints(self):
        nexus.takeover("T-001", "codex", session="C")
        self.assertEqual(len(nexus.checkpoints("T-001")), 1)


class Handoff(unittest.TestCase):
    def test_modified_tracked_file_name_is_not_truncated(self):
        d = tempfile.mkdtemp()
        try:
            sh("git", "init", "--quiet", "-b", "feat/x", cwd=d)
            write(os.path.join(d, "alpha.txt"), "a")
            sh("git", "add", "alpha.txt", cwd=d)
            sh("git", *GIT_ID, "commit", "-qm", "first", cwd=d)
            write(os.path.join(d, "alpha.txt"), "changed")
            out = nexus.handoff(d)
            self.assertIn("`alpha.txt`", out)
        finally:
            shutil.rmtree(d, ignore_errors=True)


class Bundles(unittest.TestCase):
    def setUp(self):
        self.sb = Sandbox()
        self.sb.tasks([task("T-001")])
        self.p = Project(self.sb.dir)
        nexus.claim("T-001", "claude", session="S", branch="feat/x")
        self.p.commit("b.txt")
        self.head = self.p.commit("c.txt")
        self.out = os.path.join(self.sb.dir, "t001.bundle")

    def tearDown(self):
        self.sb.close()

    def test_round_trip_reproduces_exact_head_in_a_fresh_clone(self):
        m, recorded = nexus.bundle("T-001", "claude", repo=self.p.work, out=self.out, session="S")
        self.assertTrue(recorded)
        self.assertEqual(m["head"], self.head)
        self.assertEqual(m["base"], self.p.main_sha)
        with open(self.out, "rb") as f:
            self.assertEqual(m["sha256"], hashlib.sha256(f.read()).hexdigest())
        self.assertEqual(nexus.checkpoints("T-001")[-1]["level"], "bundle")
        other = self.p.clone("proj-other")
        branch, _ = nexus.resume(self.out, repo=other)
        self.assertEqual(branch, "feat/x")
        self.assertEqual(git_out("rev-parse", "refs/heads/feat/x", cwd=other), self.head)

    def test_bundle_reports_why_it_was_not_recorded(self):
        m, recorded = nexus.bundle("T-001", "claude", repo=self.p.work, out=self.out, session="WRONG")
        self.assertFalse(recorded)
        self.assertIn("session S", m["not_recorded"])

    def test_resume_is_idempotent_when_branch_already_at_head(self):
        nexus.bundle("T-001", "claude", repo=self.p.work, out=self.out, session="S")
        other = self.p.clone("proj-other")
        nexus.resume(self.out, repo=other)
        branch, _ = nexus.resume(self.out, repo=other)
        self.assertEqual(git_out("rev-parse", f"refs/heads/{branch}", cwd=other), self.head)

    def test_tampered_bundle_is_rejected(self):
        nexus.bundle("T-001", "claude", repo=self.p.work, out=self.out, session="S")
        with open(self.out, "r+b") as f:
            f.seek(-5, os.SEEK_END)
            b = f.read(1)
            f.seek(-5, os.SEEK_END)
            f.write(bytes([b[0] ^ 0xFF]))
        other = self.p.clone("proj-other")
        with self.assertRaisesRegex(nexus.NexusError, "hash mismatch"):
            nexus.resume(self.out, repo=other)
        self.assertEqual(git_out("branch", "--list", "feat/x", cwd=other), "")

    def test_resume_refuses_when_base_is_not_on_origin(self):
        nexus.bundle("T-001", "claude", repo=self.p.work, out=self.out, session="S")
        stranger = os.path.join(self.sb.dir, "stranger")
        sh("git", "init", "-q", "-b", "main", stranger, cwd=self.sb.dir)
        write(os.path.join(stranger, "z.txt"), "z")
        sh("git", "add", "z.txt", cwd=stranger)
        sh("git", *GIT_ID, "commit", "-qm", "unrelated", cwd=stranger)
        with self.assertRaisesRegex(nexus.NexusError, "base"):
            nexus.resume(self.out, repo=stranger)

    def test_dirty_tree_refuses_to_bundle(self):
        write(os.path.join(self.p.work, "d.txt"), "uncommitted")
        with self.assertRaisesRegex(nexus.NexusError, "uncommitted"):
            nexus.bundle("T-001", "claude", repo=self.p.work, out=self.out, session="S")

    def test_bundle_still_written_when_lease_remote_is_unreachable(self):
        os.environ["NEXUS_REMOTE"] = "/nonexistent/remote.git"
        try:
            m, recorded = nexus.bundle("T-001", "claude", repo=self.p.work, out=self.out, session="S")
        finally:
            os.environ.pop("NEXUS_REMOTE")
        self.assertFalse(recorded)
        self.assertTrue(os.path.exists(self.out))
        self.assertTrue(os.path.exists(self.out + ".json"))
        self.assertEqual(m["head"], self.head)


class OpenPrWarning(unittest.TestCase):
    def test_lists_open_prs_from_gh_and_skips_quietly_without_it(self):
        d = tempfile.mkdtemp()
        try:
            fake = os.path.join(d, "gh")
            write(fake, "#!/bin/sh\necho https://github.com/o/r/pull/7\n")
            os.chmod(fake, os.stat(fake).st_mode | stat.S_IEXEC)
            os.environ["NEXUS_GH"] = fake
            self.assertEqual(nexus.open_prs_naming("T-001"), ["https://github.com/o/r/pull/7"])
            os.environ["NEXUS_GH"] = os.path.join(d, "missing-gh")
            self.assertIsNone(nexus.open_prs_naming("T-001"))
        finally:
            os.environ.pop("NEXUS_GH", None)
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
