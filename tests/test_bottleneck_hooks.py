import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import bottleneck_hooks as bh

OLD, HEAD = "a" * 40, "b" * 40


def ev(body, at, head=None, n=1):
    url = f"https://github.com/duffpowell-commits/x/pull/1#{n}"
    if head:
        return dict(body=body, html_url=url, commit_id=head, submitted_at=at)
    return dict(body=body, html_url=url, created_at=at)


def pull(repo, number, comments=(), reviews=(), branch="claude/x"):
    return dict(repo=repo, number=number, title="t", url=f"https://github.com/duffpowell-commits/{repo}/pull/{number}",
                head=HEAD, branch=branch, comments=list(comments), reviews=list(reviews))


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

    def test_page_parsing(self):
        html = '<iframe src="https://html-classic.itch.zone/html/22312021/index.html?v=1798734359"><strong title="the-devil-you-owe-167.apk">'
        self.assertEqual(bh.parse_page(html), dict(web="22312021@1798734359", web_at="2026-12-31T16:25:59Z", apks=["the-devil-you-owe-167.apk"]))
        with self.assertRaises(ValueError):
            bh.parse_page("<html>nothing here</html>")

    # hook 2
    def test_foxup_plays_first_even_when_newer(self):
        self.snap["pulls"] = [pull("hunter", 1, reviews=[ev("FRESH-EYES REVIEW: PASS bbbbbbb", "2026-12-31T12:00:00Z", HEAD)]),
                              pull("Honesty", 2, reviews=[ev("FRESH-EYES REVIEW: PASS bbbbbbb", "2026-12-31T18:00:00Z", HEAD)])]
        self.assertEqual([(r["item"], r["late"]) for r in self.rows("vig-play-queue")],
                         [("Total Foxup Honesty#2", False), ("The Devil You Owe hunter#1", True)])

    def test_vig_verdict_clears_only_its_own_head(self):
        ok = ev("FRESH-EYES REVIEW: PASS", "2026-12-31T12:00:00Z", HEAD)
        play = "Vig actual LOW Web QA PASS, exact head {}"
        self.snap["pulls"] = [pull("Honesty", 2, [ev(play.format(OLD), "2026-12-31T13:00:00Z")], [ok])]
        self.assertEqual(len(self.rows("vig-play-queue")), 1)
        self.snap["pulls"] = [pull("Honesty", 2, [ev(play.format(HEAD), "2026-12-31T13:00:00Z")], [ok])]
        self.assertEqual(self.rows("vig-play-queue"), [])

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
                                             ev("CLAUDE CROSS-REVIEW: PARTIAL", "2026-12-31T15:48:49Z", HEAD)], "codex/x")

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
                                   [ev("FRESH-EYES REVIEW: PASS", "2026-12-24T04:37:51Z", HEAD)])]
        self.assertEqual(self.rows("vig-play-queue"), [])
        self.assertEqual(self.rows("owed-fixes")[0]["owner"], "Claude")

    # kill switches
    def test_each_switch_stops_its_hook_and_says_so(self):
        self.page("22257205@1798662320", [["f" * 40, "2026-12-31T07:34:02Z", "47"], ["28c84c6a" + "0" * 32, "2026-12-30T20:06:21Z", "44"]])
        self.snap["pulls"] = [self.torch(), pull("Honesty", 2, reviews=[ev("FRESH-EYES REVIEW: PASS", "2026-12-31T12:00:00Z", HEAD)])]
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

    def test_nothing_is_left_out_silently(self):
        self.snap["pulls"] = [pull("wwr", 64), pull("spa-day", 2), pull("Rush", 75)]
        out = bh.check(self.snap, self.reg)
        self.assertEqual([u.split(":")[0] for u in out["not_watched"]], ["wwr#64", "spa-day#2"])
        self.assertTrue(out["quiet"][0].startswith("Rush#75"))


if __name__ == "__main__":
    unittest.main()
