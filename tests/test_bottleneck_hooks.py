import copy
import json
import sys
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import bottleneck_hooks as bh

OLD, HEAD = "a" * 40, "b" * 40
SIGNED = "FRESH-EYES REVIEW: PASS bbbbbbb\n\nAI-Agent: Codex"
GREEN = dict(state="green", build=True, at="2026-12-31T11:00:00Z")


def ev(body, at, head=None, n=1):
    url = f"https://github.com/duffpowell-commits/x/pull/1#{n}"
    if head:
        return dict(body=body, html_url=url, commit_id=head, submitted_at=at)
    return dict(body=body, html_url=url, created_at=at)


def pull(repo, number, comments=(), reviews=(), branch="claude/x", builders=("claude",), ci=GREEN):
    return dict(repo=repo, number=number, title="t", url=f"https://github.com/duffpowell-commits/{repo}/pull/{number}",
                head=HEAD, branch=branch, builders=list(builders), ci=ci, comments=list(comments), reviews=list(reviews))


class Hooks(unittest.TestCase):
    def setUp(self):
        self.reg = json.loads((ROOT / "studio/hooks.json").read_text())
        self.snap = dict(now="2026-12-31T18:30:00Z", pulls=[], itch={}, main={}, unread=[])

    def rows(self, hook):
        return bh.check(self.snap, self.reg)["hooks"][hook]["rows"]

    # hook 1
    def page(self, web, commits, apks=()):
        self.snap["itch"]["total-foxup"] = dict(web=web, web_at="2026-12-30T20:25:20Z", apks=list(apks))
        self.snap["main"]["Honesty"] = commits

    def test_drift_is_aged_from_the_first_merge_the_page_lacks(self):
        self.page("22257205@1798662320", [["f" * 40, "2026-12-31T07:34:02Z", "47"], ["e" * 40, "2026-12-30T21:17:27Z", "32"],
                                          ["28c84c6a" + "0" * 32, "2026-12-30T20:06:21Z", "44"]])
        row = self.rows("current-builds")[0]
        self.assertEqual((row["item"], row["age_min"], row["late"]), ("Total Foxup", 21 * 60 + 12, True))
        self.snap["main"]["Honesty"] = self.snap["main"]["Honesty"][2:]
        self.assertEqual(self.rows("current-builds"), [])

    def test_a_swap_nobody_recorded_is_flagged_not_trusted(self):
        self.page("999@1798700000", [["f" * 40, "2026-12-31T07:34:02Z", "47"]])
        self.assertIn("nobody has recorded", self.rows("current-builds")[0]["what"])

    def test_unreadable_page_is_unknown_not_clean(self):
        self.assertTrue(any(u.startswith("Total Foxup") for u in bh.check(self.snap, self.reg)["unread"]))

    def drift(self, live="28c84c6a", **game):
        self.page("22257205@1798662320", [["f" * 40, "2026-12-31T07:34:02Z", "47"], ["d" * 40, "2026-12-30T22:00:00Z", "46"],
                                          ["28c84c6a" + "0" * 32, "2026-12-30T20:06:21Z", "44"]])
        self.reg["games"][0].pop("approved_release", None)
        self.reg["games"][0].update(game)
        return self.rows("current-builds")[0]["next"]

    def test_newer_main_is_drift_not_permission_to_swap(self):
        step = self.drift()
        self.assertIn("not a swap order", step)
        self.assertNotIn("ffffffff", step)
        self.assertIn("Release hold: art first", self.drift(release_hold="art first"))

    def test_only_the_exact_approved_build_and_channel_is_named(self):
        ok = dict(build=9, commit="dddddddd", channel="browser", by="Duff", at="Dec 31")
        step = self.drift(approved_release=ok)
        self.assertIn("browser build 9 (dddddddd) only", step)
        self.assertIn("check that still stands", step)
        self.assertIn("not a swap order", self.drift(approved_release=dict(ok, channel="Android")))
        self.assertIn("isn't on main", self.drift(approved_release=dict(ok, commit="99999999")))
        self.assertIn("no release OK", self.drift(approved_release=dict(ok, commit="28c84c6a")))

    def test_an_old_android_file_is_not_a_swap_order(self):
        self.reg["games"][0]["live_builds"]["22257205@1798662320"]["build"] = 130
        self.page("22257205@1798662320", [["28c84c6a" + "0" * 32, "2026-12-30T20:06:21Z", "44"]], ["foxup-120.apk"])
        self.assertIn("not a swap order", self.rows("current-builds")[0]["next"])

    def test_no_registry_entry_orders_a_swap(self):
        self.assertFalse([g["name"] for g in self.reg["games"] if "swap_note" in g or "apk_note" in g])

    def test_page_parsing(self):
        html = '<iframe src="https://html-classic.itch.zone/html/22312021/index.html?v=1798734359"><strong title="the-devil-you-owe-167.apk">'
        self.assertEqual(bh.parse_page(html), dict(web="22312021@1798734359", web_at="2026-12-31T16:25:59Z", apks=["the-devil-you-owe-167.apk"]))
        with self.assertRaises(ValueError):
            bh.parse_page("<html>nothing here</html>")

    # hook 2
    def test_foxup_plays_first_even_when_newer(self):
        self.snap["pulls"] = [pull("hunter", 1, reviews=[ev(SIGNED, "2026-12-31T12:00:00Z", HEAD)]),
                              pull("Honesty", 2, reviews=[ev(SIGNED, "2026-12-31T18:00:00Z", HEAD)])]
        self.assertEqual([(r["item"], r["late"]) for r in self.rows("vig-play-queue")],
                         [("Total Foxup Honesty#2", False), ("The Devil You Owe hunter#1", True)])

    def test_vig_verdict_clears_only_its_own_head(self):
        ok = ev(SIGNED, "2026-12-31T12:00:00Z", HEAD)
        play = "Vig actual LOW Web QA PASS, exact head {}"
        self.snap["pulls"] = [pull("Honesty", 2, [ev(play.format(OLD), "2026-12-31T13:00:00Z")], [ok])]
        self.assertEqual(len(self.rows("vig-play-queue")), 1)
        self.snap["pulls"] = [pull("Honesty", 2, [ev(play.format(HEAD), "2026-12-31T13:00:00Z")], [ok])]
        self.assertEqual(self.rows("vig-play-queue"), [])

    def gate(self, text, builders=("codex",), branch="codex/x", ci=GREEN, comment=False):
        e = ev(text, "2026-12-31T12:00:00Z", None if comment else HEAD)
        self.snap["pulls"] = [pull("Honesty", 2, [e] if comment else [], [] if comment else [e], branch, builders, ci)]
        out = bh.check(self.snap, self.reg)
        return len(out["hooks"]["vig-play-queue"]["rows"]), " ".join(out["awaiting"])

    def test_builder_cannot_clear_itself_whatever_the_case_or_branch(self):
        for name in ("Codex", "codex", "CODEX"):
            for branch in ("codex/x", "duff/project-thread-X"):
                n, why = self.gate("FRESH-EYES REVIEW: PASS\nAI-Agent: " + name, branch=branch)
                self.assertEqual(n, 0)
                self.assertIn("reviewed its own commits", why)
        self.assertEqual(self.gate("FRESH-EYES REVIEW: PASS\nAI-Agent: Claude"), (1, ""))

    def test_a_reviewer_with_any_commit_in_the_pr_is_not_independent(self):
        self.assertIn("own commits", self.gate(SIGNED, ("codex", "claude"))[1])

    def test_unknown_reviewer_or_builder_is_not_cleared(self):
        self.assertIn("which AI wrote it", self.gate("FRESH-EYES REVIEW: PASS", ("claude",))[1])
        self.assertIn("which AI wrote it", self.gate("FRESH-EYES REVIEW: PASS\nAI-Agent: Codex\nAI-Agent: Claude", ("claude",))[1])
        for made in ((), ("claude", None)):
            n, why = self.gate(SIGNED, made)
            self.assertEqual(n, 0)
            self.assertIn("isn't signed", why)

    def test_ambiguous_receipts_are_not_cleared(self):
        sign = "\nAI-Agent: Codex"
        for line in ("Scoped source review PASS — CI still running", "FRESH-EYES REVIEW: PASS — CI still running",
                     "FRESH-EYES REVIEW: PASS pending the build", "FRESH-EYES REVIEW: PASS " + OLD[:6] + "1"):
            n, why = self.gate(line + sign, ("claude",))
            self.assertEqual(n, 0, line)
            self.assertTrue(why, line)
        self.assertIn("a comment", self.gate("FRESH-EYES REVIEW: PASS " + HEAD + sign, ("claude",), comment=True)[1])

    def test_red_unfinished_missing_or_unread_ci_and_no_build_wait(self):
        for ci in (None, dict(GREEN, state="red"), dict(GREEN, state="not finished"), dict(GREEN, state="missing"), dict(GREEN, build=False)):
            n, why = self.gate(SIGNED, ("claude",), ci=ci)
            self.assertEqual(n, 0, ci)
            self.assertTrue(why, ci)

    def test_an_unverified_pass_does_not_cancel_a_hold(self):
        self.snap["pulls"] = [pull("Honesty", 2, reviews=[ev("FRESH-EYES REVIEW: FAIL\nAI-Agent: Codex", "2026-12-31T12:00:00Z", HEAD),
                                                         ev("FRESH-EYES REVIEW: PASS\nAI-Agent: claude", "2026-12-31T13:00:00Z", HEAD)])]
        self.assertEqual([r["owner"] for r in self.rows("owed-fixes")], ["Claude"])

    def test_builders_hold_after_an_unverified_pass_is_still_owed(self):
        self.snap["pulls"] = [pull("hunter", 56, [ev("Holding this until #53 is in.", "2026-12-24T15:56:22Z")],
                                   [ev("FRESH-EYES REVIEW: PASS", "2026-12-24T04:37:51Z", HEAD)])]
        out = bh.check(self.snap, self.reg)
        self.assertEqual([r["what"][:18] for r in out["hooks"]["owed-fixes"]["rows"]], ["Builder's own hold"])
        self.assertEqual(out["awaiting"], [])

    def test_quiet_list_says_when_a_pass_was_not_verified(self):
        self.snap["pulls"] = [pull("Honesty", 2, reviews=[ev("FRESH-EYES REVIEW: PASS", "2026-12-24T04:37:51Z", HEAD)])]
        self.assertIn("review PASS not verified", bh.check(self.snap, self.reg)["quiet"][0])

    def test_ci_judgement(self):
        def c(name, end="success", status="completed"):
            return dict(name=name, status=status, conclusion=end)
        ok = [dict(state="success")]
        self.assertEqual(bh.judge_ci([c("test"), c("publish", "skipped")], ok), "green")
        self.assertEqual(bh.judge_ci([c("test"), c("test", "cancelled")], ok), "green")
        self.assertEqual(bh.judge_ci([c("lock"), c("test", "cancelled")], ok), "red")
        self.assertEqual(bh.judge_ci([c("test", "failure"), c("lock")], ok), "red")
        self.assertEqual(bh.judge_ci([c("test", None, "in_progress"), c("lock")], ok), "not finished")
        self.assertEqual(bh.judge_ci([c("test")], [dict(state="pending")]), "not finished")
        self.assertEqual(bh.judge_ci([c("test")], [dict(state="failure")]), "red")
        self.assertEqual(bh.judge_ci([], []), "missing")
        self.assertEqual(bh.judge_ci([c("publish", "skipped")], []), "missing")

    def test_ci_reads_this_head_and_needs_a_live_build_file(self):
        def answers(name, expired=False, total=1):
            def get(path):
                self.assertIn(HEAD if "artifacts" not in path else "/7/", path)
                if "check-runs" in path:
                    return dict(total_count=total, check_runs=[dict(name="test", status="completed", conclusion="success", completed_at="2026-12-31T11:00:00Z")])
                if "/status" in path:
                    return dict(total_count=0, statuses=[])
                return dict(artifacts=[dict(name=name, expired=expired)]) if "artifacts" in path else dict(workflow_runs=[dict(id=7)])
            with mock.patch.object(bh, "get", get):
                return bh.ci_state("Honesty", HEAD)
        # Real names from the games' workflows on Dec 31 2026.
        for name in ("apk", "web", "apk-release", "slop-wars-campaign-apk", "lethemoor-web", "grandma-slice1-web"):
            self.assertEqual(answers(name), dict(state="green", build=True, at="2026-12-31T11:00:00Z"), name)
        for name in ("renders", "web_first_frame", "web-debug-force-twist", "campaign-check-logs", "receipt"):
            self.assertFalse(answers(name)["build"], name)
        self.assertFalse(answers("apk", expired=True)["build"])
        self.assertNotEqual(answers("apk", total=101)["state"], "green")

    def test_who_made_a_commit(self):
        def commit(msg, name="3 Eyed Fox Studios"):
            return dict(commit=dict(message=msg, author=dict(name=name)))
        self.assertEqual(bh.author(commit("Fix\n\nAI-Agent: Codex")), "codex")
        self.assertEqual(bh.author(commit("Fix", "Claude")), "claude")
        self.assertIsNone(bh.author(commit("Fix")))

    def test_stage_only_and_notes_to_vig_are_not_play(self):
        for text in ("Vig | Foxup B128 stage-only PASS, " + HEAD, "**Vig: the web copy of `" + HEAD + "` is staged, play it. PASS list below",
                     "**Vig's one hold is fixed, PASS. New head " + HEAD):
            self.assertIsNone(bh.verdict(dict(text=text, review=False)), text)

    def test_pass_with_a_gate_hold_waits_on_the_reviewer_not_vig(self):
        self.snap["pulls"] = [pull("pirate-rpg", 19, [ev("**Build receipts for exact head `" + HEAD + "`**", "2026-12-31T18:03:01Z")],
                                   [ev("CODEX DELTA REVIEW: PASS bbbbbbb — code hold cleared; final CI/fresh-eyes gate HOLD", "2026-12-31T17:58:27Z", HEAD)])]
        self.assertEqual(self.rows("vig-play-queue"), [])
        self.assertEqual([(r["owner"], r["age_min"]) for r in self.rows("owed-fixes")], [("Codex", 26)])

    # hook 3
    def torch(self, *comments):
        return pull("rnddnd", 17, comments, [ev("FRESH-EYES REVIEW: PASS\n\nAI-Agent: codex", "2026-12-26T03:12:17Z", HEAD),
                                             ev("CLAUDE CROSS-REVIEW: PARTIAL", "2026-12-31T15:48:49Z", HEAD)], "codex/x", ("codex",))

    def test_torch_fix_is_first_and_codex_owes_it(self):
        self.snap["pulls"] = [pull("hunter", 5, reviews=[ev("FRESH-EYES REVIEW: FAIL", "2026-12-20T00:00:00Z", HEAD)]), self.torch()]
        first = self.rows("owed-fixes")[0]
        self.assertEqual((first["key"], first["owner"], first["age_min"], first["late"]), ("rnddnd#17", "Codex", 161, True))

    def test_a_new_head_clears_the_owed_fix(self):
        p = self.torch()
        p["head"] = "c" * 40
        self.snap["pulls"] = [p]
        self.assertEqual(self.rows("owed-fixes"), [])

    def test_builders_own_pass_is_not_a_cross_review(self):
        p = self.torch()
        p["reviews"] = p["reviews"][:1]
        self.snap["pulls"] = [p]
        self.assertEqual(self.rows("vig-play-queue"), [])

    def test_chase_waits_out_its_cooldown_and_is_not_an_answer(self):
        self.snap["pulls"] = [self.torch(ev(bh.MARK + "\nCodex: the fix for " + HEAD + " is still owed. Evidence", "2026-12-31T17:00:00Z"))]
        row = self.rows("owed-fixes")[0]
        self.assertEqual((row["owner"], row["chase"]), ("Codex", False))
        self.assertIn("(chased, waiting)", row["next"])
        self.snap["now"] = "2026-12-31T21:00:00Z"
        self.assertTrue(self.rows("owed-fixes")[0]["chase"])

    def test_builders_hold_is_owed_by_the_builder(self):
        self.snap["pulls"] = [pull("hunter", 56, [ev("Holding this until #53 is in.", "2026-12-24T15:56:22Z")],
                                   [ev(SIGNED, "2026-12-24T04:37:51Z", HEAD)])]
        self.assertEqual(self.rows("vig-play-queue"), [])
        self.assertEqual(self.rows("owed-fixes")[0]["owner"], "Claude")

    # kill switches
    def collected(self):
        """Run the real collect with every way out to the network counted."""
        calls = dict(api=[], history=[], itch=[])

        def get(path):
            calls["api"].append(path)
            return []

        def page(req, timeout=0):
            calls["itch"].append(req)
            raise OSError("offline test")

        def history(repo):
            calls["history"].append(repo)
            return []
        with mock.patch.object(bh, "get", get), mock.patch.object(bh, "main_history", history), \
                mock.patch.object(bh.urllib.request, "urlopen", page), mock.patch.object(bh.sys, "stderr"):
            snap = bh.collect(self.reg)
        return snap, {k: len(v) for k, v in calls.items()}

    def test_all_off_collects_nothing(self):
        games, pages = len(self.reg["games"]), sum(bool(g["page"]) for g in self.reg["games"])
        self.assertEqual(self.collected()[1], dict(api=games, history=pages, itch=pages))
        self.reg["all_enabled"] = False
        snap, calls = self.collected()
        self.assertEqual(calls, dict(api=0, history=0, itch=0))
        self.assertEqual((snap["collected"], snap["pulls"], snap["unread"]), ([], [], []))
        for name in bh.HOOKS:
            self.reg["hooks"][name]["enabled"] = False
        self.reg["all_enabled"] = True
        self.assertEqual(self.collected()[1], dict(api=0, history=0, itch=0))

    def test_one_switch_stops_only_the_reads_nobody_else_needs(self):
        games, pages = len(self.reg["games"]), sum(bool(g["page"]) for g in self.reg["games"])
        self.reg["hooks"]["current-builds"]["enabled"] = False
        self.assertEqual(self.collected()[1], dict(api=games, history=0, itch=0))
        self.reg["hooks"]["vig-play-queue"]["enabled"] = False
        self.assertEqual(self.collected()[1]["api"], games)
        self.reg["hooks"]["current-builds"]["enabled"] = True
        self.reg["hooks"]["owed-fixes"]["enabled"] = False
        self.assertEqual(self.collected()[1], dict(api=0, history=pages, itch=pages))

    def test_ci_is_read_only_for_vigs_hook(self):
        p = dict(number=2, title="t", html_url="u", head=dict(sha=HEAD, ref="claude/x"))
        commit = dict(parents=[1], commit=dict(message="x\n\nAI-Agent: claude", author=dict(name="Claude")))
        review = dict(body=SIGNED, html_url="u#1", commit_id=HEAD, submitted_at="2026-12-31T12:00:00Z")

        def api(path):
            return [p] if "state=open" in path and path.startswith("Honesty") else [commit] if "/commits" in path else [review] if "/reviews" in path else []
        self.reg["hooks"]["current-builds"]["enabled"] = False
        for on in (True, False):
            self.reg["hooks"]["vig-play-queue"]["enabled"] = on
            with mock.patch.object(bh, "api", api), mock.patch.object(bh, "ci_state", return_value=GREEN) as ci:
                self.snap = bh.collect(self.reg)
            self.assertEqual(ci.call_count, int(on))
            self.assertEqual(len(self.rows("vig-play-queue")), int(on))

    def test_off_means_no_verdicts_are_worked_out(self):
        self.snap["pulls"] = [self.torch()]
        for name in bh.PR_HOOKS:
            self.reg["hooks"][name]["enabled"] = False
        with mock.patch.object(bh, "state", side_effect=AssertionError("read a PR while off")):
            out = bh.check(self.snap, self.reg)
        self.assertEqual((out["quiet"], out["awaiting"], out["not_watched"]), ([], [], []))

    def test_a_hook_switched_on_after_collecting_is_unknown_not_clean(self):
        self.snap["collected"] = ["owed-fixes"]
        self.assertTrue(any(u.startswith("vig-play-queue") for u in bh.check(self.snap, self.reg)["unread"]))

    def test_nothing_runs_on_a_schedule(self):
        self.assertNotIn("cron:", (ROOT / ".github/workflows/bottleneck_hooks.yml").read_text())

    def test_each_switch_stops_its_hook_and_says_so(self):
        self.page("22257205@1798662320", [["f" * 40, "2026-12-31T07:34:02Z", "47"], ["28c84c6a" + "0" * 32, "2026-12-30T20:06:21Z", "44"]])
        self.snap["pulls"] = [self.torch(), pull("Honesty", 2, reviews=[ev(SIGNED, "2026-12-31T12:00:00Z", HEAD)])]
        for name in bh.HOOKS:
            self.assertTrue(any(r["late"] for r in self.rows(name)), name)
            reg = copy.deepcopy(self.reg)
            reg["hooks"][name]["enabled"] = False
            out = bh.check(self.snap, reg)
            self.assertEqual(out["hooks"][name], dict(on=False, rows=[]))
            self.assertTrue(all(out["hooks"][n]["on"] for n in bh.HOOKS if n != name))
            self.assertIn(f"## {name}: OFF by kill switch", bh.render(out))
        self.reg["all_enabled"] = False
        self.assertFalse(any(h["on"] for h in bh.check(self.snap, self.reg)["hooks"].values()))

    def test_a_hook_without_a_switch_refuses_to_run(self):
        del self.reg["hooks"]["owed-fixes"]
        with self.assertRaises(SystemExit):
            bh.check(self.snap, self.reg)
        with self.assertRaises(SystemExit):
            self.collected()

    def test_nothing_is_left_out_silently(self):
        self.snap["pulls"] = [pull("wwr", 64), pull("spa-day", 2), pull("Rush", 75)]
        out = bh.check(self.snap, self.reg)
        self.assertEqual([u.split(":")[0] for u in out["not_watched"]], ["wwr#64", "spa-day#2"])
        self.assertTrue(out["quiet"][0].startswith("Rush#75"))


if __name__ == "__main__":
    unittest.main()
