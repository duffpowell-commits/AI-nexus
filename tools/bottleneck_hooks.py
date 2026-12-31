#!/usr/bin/env python3
"""bottleneck_hooks.py: three read-only watches for studio work that is stuck. Stdlib only.

  python3 tools/bottleneck_hooks.py collect --out snap.json [--prs FILE] [--itch DIR]
  python3 tools/bottleneck_hooks.py check snap.json [--json]

collect asks for nothing a switched-off hook would need: with every switch off it makes no request at all.
Otherwise it reads main's history with git, pull requests from the GitHub API (GH_TOKEN) or --prs, and the
public itch pages directly or from --itch DIR (<page>.html). A source that can't be read is listed under
"Could not read" in the report; it is never treated as clean.
check judges a snapshot and changes nothing. It prints who owes what and for how long.
No row is permission to swap, publish, merge or play: a build is only called approved when studio/hooks.json
records Duff's approval of that exact build, and a head only reaches Vig's queue with an independent, signed,
formal PASS on it, green CI and a build to play. Anything short of that is listed as waiting, with the reason.

Hooks, thresholds, kill switches, page builds and exclusions are in studio/hooks.json.
"""
import argparse
import datetime as dt
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OWNER = "duffpowell-commits"
MARK = "<!-- bottleneck-hook:owed-fixes -->"
VERDICT = re.compile(r"\b(PASS|FAIL|PARTIAL|HOLD)(?=\b|\d)")
VIG = re.compile(r"^\W*(?:[^\n]{0,40}\|\s*)?vig\b(?!['’]|:)", re.I)
AGENTS = ("claude", "codex", "chatgpt", "grok", "gemini")
TRAILER = re.compile(r"^\W*AI-Agent:[ \t]*([A-Za-z]+)", re.I | re.M)
FORMAL = re.compile(r"^\W*[\w -]{0,40}\breview\W{0,3}:\W{0,4}PASS\b", re.I)
UNSETTLED = re.compile(r"\b(pending|running|in progress|not|conditional|provisional|scoped|stage-only|await\w*|wait\w*|until|unless|subject to)\b", re.I)
PLAYABLE = re.compile(r"(^|-)(apk|web)(-release)?$", re.I)  # the artifact names the games' build.yml files use
PR_HOOKS = ("vig-play-queue", "owed-fixes")
REVIEW = re.compile(r"fresh-eyes|cross-review|re-review|delta re|codex[^\n]{0,20}review:|source\W+review", re.I)


def ts(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00"))


def age(minutes):
    m = int(minutes)
    return f"{m // 1440}d {m % 1440 // 60}h" if m >= 1440 else f"{m // 60}h {m % 60:02d}m"


def is_on(reg, name):
    """The kill switch. A hook with no switch refuses to run, and anything but a plain true is off."""
    cfg = reg["hooks"].get(name)
    if cfg is None:
        raise SystemExit(f"studio/hooks.json has no entry for {name}: every hook needs a kill switch")
    return reg.get("all_enabled") is True and cfg.get("enabled") is True


# ---------- reading a pull request ----------

def events(pr):
    out = [dict(at=r["submitted_at"], text=r["body"] or "", url=r["html_url"], head=r["commit_id"], review=True)
           for r in pr["reviews"]]
    out += [dict(at=c["created_at"], text=c["body"] or "", url=c["html_url"], head=None, review=False)
            for c in pr["comments"]]
    return sorted(out, key=lambda e: ts(e["at"]))


def on_head(e, head):
    """A formal review counts for its own commit. A comment counts if it names the head."""
    return e["head"] == head if e["review"] else head[:7] in e["text"]


def result(line):
    """Strictest word in a headline. 'PASS ... gate HOLD' passes the code but still owes a closing receipt."""
    words = VERDICT.findall(line)
    for w in ("FAIL", "PARTIAL"):
        if w in words:
            return w
    if "HOLD" in words:
        return "PASS-HOLD" if "PASS" in words else "HOLD"
    return "PASS" if words else None


def verdict(e):
    """(who, result) when this event is a verdict, else None. who is 'vig' or 'source'."""
    text = e["text"].strip()
    first = text.split("\n")[0][:300]
    if MARK in text:
        return None
    if VIG.match(text):
        if re.search(r"stage-only|not a source verdict|queue ACK|evidence archive|evidence restored|supplemental", text[:300], re.I):
            return None
        if re.search(r"\bactual\b|\bplay\b|QA receipt", first, re.I) and result(first):
            return "vig", result(first)
        return None
    if (e["review"] or REVIEW.search(first)) and result(first):
        return "source", result(first)
    return None


def signer(text):
    """Which AI signed a review: its AI-Agent line, or its name in the headline. None if absent or in conflict."""
    first = text.strip().split("\n")[0][:300]
    names = {n.lower() for n in TRAILER.findall(text)}
    names |= {n.lower() for n in re.findall(r"\(\s*(%s)\s*[;,)]" % "|".join(AGENTS), first, re.I)}
    names |= {n.lower() for n in re.findall(r"^\W*(%s)\b[\w -]*review" % "|".join(AGENTS), first, re.I)}
    return names.pop() if len(names) == 1 and names <= set(AGENTS) else None


def author(commit):
    """Who made one commit from the API: its AI-Agent line, else an AI's own author name, else None."""
    names = {n.lower() for n in TRAILER.findall(commit["commit"]["message"])} or {commit["commit"]["author"]["name"].lower()}
    return names.pop() if len(names) == 1 and names <= set(AGENTS) else None


def builder(pr):
    """Who owes the next push: whoever signed the newest signed commit. A branch name proves nothing."""
    return next((b.capitalize() for b in reversed(pr.get("builders") or []) if b), "Builder (commits unsigned)")


def not_cleared(pr, e):
    """Why this PASS doesn't clear the head for play, or None when it does."""
    first = e["text"].strip().split("\n")[0][:300]
    if not e["review"]:
        return "the PASS is a comment, not a formal review of this commit"
    if not FORMAL.match(first) or UNSETTLED.search(first):
        return "the headline isn't a plain 'REVIEW: PASS'"
    shas = re.findall(r"\b(?=[0-9a-f]*\d)[0-9a-f]{7,40}\b", first)
    if shas and not any(pr["head"].startswith(x) for x in shas):
        return "the headline names another commit"
    who, made = signer(e["text"]), pr.get("builders") or []
    if not who:
        return "the review doesn't say which AI wrote it"
    if who in made:
        return f"{who.capitalize()} reviewed its own commits"
    if not made or None in made:
        return "a commit isn't signed, so nobody can tell the reviewer is independent"
    return None


def not_playable(ci):
    """Why this head has nothing ready to play, or None when CI is green and a build is there."""
    if not ci:
        return "its CI wasn't read"
    if ci["state"] != "green":
        return f"CI is {ci['state']}"
    return None if ci["build"] else "CI kept no build to play"


def state(pr):
    """Latest source and play verdicts on the current head, and anything posted after them."""
    st = dict(source=None, vig=None, cleared=None, unverified=None, later=[])
    for e in events(pr):
        v = verdict(e)
        if v and on_head(e, pr["head"]):
            who, res = v
            why = not_cleared(pr, e) if who == "source" and res == "PASS" else None
            if why:  # Never clears a head, and never cancels a hold.
                st["unverified"] = dict(at=e["at"], url=e["url"], why=why)
                continue
            st[who] = dict(result=res, at=e["at"], url=e["url"])
            st["later"] = []
            if who == "source":
                st["unverified"] = None
                st["cleared"] = (st["cleared"] or e["at"]) if res == "PASS" else None
        elif not v and (st["source"] or st["unverified"]) and not e["review"] and MARK not in e["text"]:
            st["later"].append(e)
    return st


# ---------- the three hooks ----------

def swap_step(g, channel, main, live):
    """What to do about a page behind main. Newer main is never an approval by itself."""
    ok, hold = g.get("approved_release"), g.get("release_hold")
    if ok and ok["channel"] == channel:
        if live and (live.startswith(ok["commit"]) or ok["commit"].startswith(live)):
            return "The page already runs the build Duff approved. Newer main has no release OK"
        if any(c[0].startswith(ok["commit"]) for c in main):
            return (f"Approved: {channel} build {ok['build']} ({ok['commit']}) only, {ok['by']}, {ok['at']}. "
                    "Before swapping, check that still stands and the file is that build")
        return f"The approved commit {ok['commit']} isn't on main. Ask Duff before any swap"
    if hold:
        return f"Release hold: {hold}"
    return f"Drift only, not a swap order. No approved {channel} build is recorded: Duff names the exact build first"


def current_builds(snap, reg, now):
    rows, unread = [], []
    for g in reg["games"]:
        if not g.get("page"):
            continue
        page, main = snap["itch"].get(g["page"]), snap["main"].get(g["repo"])
        if not page or not main:
            unread.append(f"{g['name']}: " + ("itch page" if not page else "main history"))
            continue
        url = f"https://3-eyedfox.itch.io/{g['page']}"
        known = g.get("live_builds", {}).get(page["web"])
        if not known:
            rows.append(dict(item=g["name"], owner="Torque", since=page["web_at"], url=url,
                             what=f"The page has a browser build nobody has recorded ({page['web']})",
                             next="Say which commit it is, and add it to studio/hooks.json"))
            continue
        # main is newest first: [sha, committed_at, subject]
        if "commit" in known:
            i = next((n for n, c in enumerate(main) if c[0].startswith(known["commit"])), None)
            if i is None:
                unread.append(f"{g['name']}: live commit {known['commit']} isn't on main's first-parent history")
                continue
            newer = main[:i]
        else:
            newer = [c for c in main if ts(c[1]) > ts(known["before"])]
        if newer:
            rows.append(dict(item=g["name"], owner="Torque", since=newer[-1][1], url=url,
                             what=f"The page runs {known.get('commit') or known['source'].split(';')[0]}; main is {main[0][0][:8]}, {len(newer)} step(s) ahead",
                             next=swap_step(g, "browser", main, known.get("commit"))))
        # itch doesn't show when a download was uploaded, so an APK is judged only by the number in its name.
        for apk in page["apks"]:
            if apk in g.get("ignore_files", []):
                continue
            n = re.search(r"(\d{2,})", apk)
            if not n or "build" not in known:
                unread.append(f"{g['name']}: which build {apk} is")
            elif int(n[1]) < known["build"]:
                rows.append(dict(item=f"{g['name']} (Android)", owner="Torque", since=page["web_at"], url=url,
                                 what=f"The download is {apk}; the browser build is {known['build']}",
                                 next=swap_step(g, "Android", main, None)))
    return rows, unread, []


def watched(snap, reg):
    names = {g["repo"]: g for g in reg["games"]}
    return [(p, names[p["repo"]]) for p in snap["pulls"]
            if p["repo"] in names and f"{p['repo']}#{p['number']}" not in reg["not_watched"]]


def held(st):
    """The builder's own note that this head is parked until they push a new one."""
    return next((e for e in st["later"] if re.match(r"\W*holding\b", e["text"], re.I)), None)


def vig_queue(snap, reg, now):
    rows, waiting = [], []
    for pr, g in watched(snap, reg):
        st, key = state(pr), f"{pr['repo']}#{pr['number']}"
        if g.get("no_play") or key in reg["no_play"] or st["vig"] or held(st):
            continue
        why = not_playable(pr.get("ci")) if st["cleared"] else st["unverified"] and st["unverified"]["why"]
        if why:
            waiting.append(f"{g['name']} {key} at {pr['head'][:8]}: {why}")
        elif st["cleared"]:
            since = max(st["cleared"], pr["ci"]["at"], key=ts)
            rows.append(dict(item=f"{g['name']} {key}", owner="Vig", since=since, url=pr["url"],
                             what=f"{pr['head'][:8]} has an independent PASS, green CI and a build, and no play verdict",
                             next="Play this exact head and post the verdict on the PR"))
    return rows, [], waiting


def signer_of(pr, v):
    who = next((signer(e["text"]) for e in events(pr) if e["url"] == v["url"]), None)
    return who and who.capitalize()


def owed_fixes(snap, reg, now):
    rows = []
    for pr, g in watched(snap, reg):
        st = state(pr)
        key, hold = f"{pr['repo']}#{pr['number']}", held(st)
        bad = [st[k] for k in ("source", "vig") if st[k] and st[k]["result"] != "PASS"]
        if hold:
            bad = [dict(result="Builder's own hold", at=hold["at"], url=hold["url"])]
        if not bad:
            continue
        v = min(bad, key=lambda x: ts(x["at"]))
        # Evidence posted for the same head after a source hold puts the next move back on the reviewer.
        proof = [e for e in st["later"] if pr["head"][:7] in e["text"]
                 and re.search(r"evidence|receipt|is green|CI green", e["text"][:300], re.I)]
        chased = [e["at"] for e in events(pr) if MARK in e["text"]]
        reviewer = signer_of(pr, v) or "The reviewer"
        if v is st["source"] and proof:
            row = dict(owner=reviewer, since=proof[0]["at"], what=f"Evidence is posted for {pr['head'][:8]} after its {v['result']}, with no new verdict",
                       next="Re-review this head and post the verdict on the PR")
        else:
            row = dict(owner=builder(pr), since=v["at"], what=f"{v['result']} on {pr['head'][:8]} and no new head",
                       next="Post the CI receipt for this head" if v["result"] == "PASS-HOLD" else "Push the fix to this PR and post the new head")
        quiet = not chased or (now - ts(chased[-1])).total_seconds() / 60 >= reg["chase_cooldown_min"]
        row["next"] += " (chase due)" if quiet else " (chased, waiting)"
        rows.append(dict(row, item=f"{g['name']} {key}", key=key, url=v["url"], chase=quiet))
    return rows, [], []


HOOKS = {"current-builds": current_builds, "vig-play-queue": vig_queue, "owed-fixes": owed_fixes}


def check(snap, reg):
    now = ts(snap["now"])
    order = {g["name"]: n for n, g in enumerate(reg["games"])}
    out = dict(now=snap["now"], hooks={}, unread=list(snap.get("unread", [])), awaiting=[], quiet=[], not_watched=[])
    for name, fn in HOOKS.items():
        if not is_on(reg, name):
            out["hooks"][name] = dict(on=False, rows=[])
            continue
        cfg = reg["hooks"][name]
        if name not in snap.get("collected", HOOKS):
            out["unread"].append(f"{name}: it was off when this snapshot was collected")
        rows, unread, waiting = fn(snap, reg, now)
        out["awaiting"] += waiting
        for r in rows:
            r["age_min"] = int((now - ts(r["since"])).total_seconds() // 60)
            r["late"] = r["age_min"] >= cfg["flag_after_min"]

        def rank(r):
            return next((n for g, n in order.items() if r["item"].startswith(g)), 99)
        rows.sort(key=lambda r: (r.get("key") not in reg["owed_first"] if name == "owed-fixes" else 0,
                                 rank(r) if name == "vig-play-queue" else 0, -r["age_min"]))
        out["hooks"][name] = dict(on=True, rows=rows)
        out["unread"] += unread
    if not any(is_on(reg, n) for n in PR_HOOKS):
        return out
    seen = {g["repo"] for g in reg["games"]}
    owed = {r["url"].split("#")[0] for h in out["hooks"].values() for r in h["rows"]}
    for p, _ in watched(snap, reg):
        if p["url"] not in owed:
            st = state(p)
            none = dict(source="PASS not verified" if st["unverified"] else "no verdict", vig="no verdict")
            say = [f"{n} {st[k]['result'] if st[k] else none[k]}" for k, n in (("source", "review"), ("vig", "play"))]
            out["quiet"].append(f"{p['repo']}#{p['number']} at {p['head'][:8]}: {', '.join(say)}")
    keys = [(p, f"{p['repo']}#{p['number']}") for p in snap["pulls"]]
    out["not_watched"] = [f"{k}: " + reg["not_watched"].get(k, "repo isn't in studio/hooks.json")
                          for p, k in keys if p["repo"] not in seen or k in reg["not_watched"]]
    return out


def render(out):
    late = sum(r["late"] for h in out["hooks"].values() for r in h["rows"])
    lines = [f"# Bottlenecks at {out['now']}", "", f"Late items: **{late}**", ""]
    for name, h in out["hooks"].items():
        lines += [f"## {name}: {'on' if h['on'] else 'OFF by kill switch, nothing was checked'}", ""]
        if h["rows"]:
            lines += ["| Late | Age | Item | Owner | What | Next |", "|---|---|---|---|---|---|"]
            lines += [f"| {'YES' if r['late'] else 'no'} | {age(r['age_min'])} | [{r['item']}]({r['url']}) | {r['owner']} | {r['what']} | {r['next']} |"
                      for r in h["rows"]]
        elif h["on"]:
            lines.append("Nothing owed in what was read.")
        lines.append("")
    if out["awaiting"]:
        lines += ["## Waiting on a gate (not in Vig's queue)", ""] + [f"- {u}" for u in out["awaiting"]] + [""]
    if out["unread"]:
        lines += ["## Could not read (unknown, not clean)", ""] + [f"- {u}" for u in out["unread"]] + [""]
    if out["quiet"]:
        lines += ["## Open pull requests with no row above", ""] + [f"- {u}" for u in out["quiet"]] + [""]
    if out["not_watched"]:
        lines += ["## Not watched", ""] + [f"- {u}" for u in out["not_watched"]] + [""]
    return "\n".join(lines)


# ---------- collecting ----------

def main_history(repo):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        # No background tidy-up: it can still be writing while the folder is removed.
        subprocess.run(["git", "-c", "gc.auto=0", "-c", "maintenance.auto=false", "clone", "-q", "--bare", "--single-branch", "--branch", "main", "--filter=tree:0",
                        f"https://github.com/{OWNER}/{repo}", tmp], check=True, timeout=300, capture_output=True)
        log = subprocess.run(["git", "-C", tmp, "log", "--first-parent", "--format=%H%x09%cI%x09%s"], check=True,
                             capture_output=True, text=True).stdout
    return [line.split("\t", 2) for line in log.splitlines()]


def parse_page(html):
    """The browser build's id and version, and the name of each APK."""
    m = re.search(r"/html/([0-9-]+)/[^\"'&?]*\?v=(\d+)", html)
    if not m:
        raise ValueError("no browser build found on the page")
    when = dt.datetime.fromtimestamp(int(m.group(2)), dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    apks = list(dict.fromkeys(re.findall(r'title="([^"]+\.apk)"', html)))
    return dict(web=f"{m.group(1)}@{m.group(2)}", web_at=when, apks=apks)


def get(path):
    req = urllib.request.Request(f"https://api.github.com/repos/{OWNER}/{path}",
                                 headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def api(path):
    out, page = [], 1
    while True:
        got = get(f"{path}{'&' if '?' in path else '?'}per_page=100&page={page}")
        out += got
        if len(got) < 100:
            return out
        page += 1


def judge_ci(checks, statuses):
    """green only when every check and status on the head finished well, and there is at least one check."""
    good = {c["name"] for c in checks if c["conclusion"] == "success"}
    # A cancelled run counts as failed unless the same check also succeeded on this head.
    bad = [c for c in checks if c["status"] == "completed" and c["conclusion"] not in ("success", "skipped", "neutral")
           and not (c["conclusion"] == "cancelled" and c["name"] in good)]
    if bad or any(s["state"] in ("failure", "error") for s in statuses):
        return "red"
    if any(c["status"] != "completed" for c in checks) or any(s["state"] != "success" for s in statuses):
        return "not finished"
    return "green" if good else "missing"


def ci_state(repo, head):
    """CI on this exact commit, and whether a successful run still holds a build."""
    checks = get(f"{repo}/commits/{head}/check-runs?per_page=100")
    status = get(f"{repo}/commits/{head}/status?per_page=100")
    if checks["total_count"] > len(checks["check_runs"]) or status["total_count"] > len(status["statuses"]):
        return dict(state="unknown, too many checks to read", build=False, at=None)
    ci = dict(state=judge_ci(checks["check_runs"], status["statuses"]), build=False, at=None)
    if ci["state"] == "green":
        ci["at"] = max(c["completed_at"] for c in checks["check_runs"])
        for run in get(f"{repo}/actions/runs?head_sha={head}&status=success&per_page=100")["workflow_runs"]:
            files = get(f"{repo}/actions/runs/{run['id']}/artifacts?per_page=100")["artifacts"]
            if any(not a["expired"] and PLAYABLE.search(a["name"]) for a in files):
                ci["build"] = True
                break
    return ci


def slim_pr(repo, p, comments, reviews, commits):
    return dict(repo=repo, number=p["number"], title=p["title"], url=p["html_url"], head=p["head"]["sha"], branch=p["head"]["ref"],
                builders=[author(c) for c in commits if len(c["parents"]) < 2],
                comments=[{k: c[k] for k in ("body", "html_url", "created_at")} for c in comments],
                reviews=[{k: r[k] for k in ("body", "html_url", "commit_id", "submitted_at")} for r in reviews])


def collect(reg, prs=None, itch=None):
    snap = dict(now=dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), pulls=[], itch={}, main={}, unread=[],
                collected=[n for n in HOOKS if is_on(reg, n)])
    want_prs, want_pages = any(n in snap["collected"] for n in PR_HOOKS), "current-builds" in snap["collected"]
    if prs and want_prs:
        with open(prs, encoding="utf-8") as fh:
            snap["pulls"] = json.load(fh)
    for g in reg["games"]:
        repo = g["repo"]
        if want_prs and not prs:
            try:
                for p in api(f"{repo}/pulls?state=open"):
                    pr = slim_pr(repo, p, api(f"{repo}/issues/{p['number']}/comments"), api(f"{repo}/pulls/{p['number']}/reviews"),
                                 api(f"{repo}/pulls/{p['number']}/commits"))
                    if "vig-play-queue" in snap["collected"] and state(pr)["cleared"]:
                        pr["ci"] = ci_state(repo, pr["head"])
                    snap["pulls"].append(pr)
            except (OSError, KeyError) as e:
                snap["unread"].append(f"{g['name']}: pull requests ({e})")
        if not want_pages or not g.get("page"):
            continue
        try:
            snap["main"][repo] = main_history(repo)
        except (subprocess.SubprocessError, OSError) as e:
            print(f"{repo}: {e}", file=sys.stderr)
        try:
            if itch:
                with open(os.path.join(itch, g["page"] + ".html"), encoding="utf-8") as fh:
                    html = fh.read()
            else:
                with urllib.request.urlopen(f"https://3-eyedfox.itch.io/{g['page']}", timeout=60) as r:
                    html = r.read().decode("utf-8", "replace")
            snap["itch"][g["page"]] = parse_page(html)
        except (OSError, ValueError) as e:
            print(f"{g['page']}: {e}", file=sys.stderr)
    return snap


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--registry", default=os.path.join(HERE, "studio", "hooks.json"))
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("collect")
    c.add_argument("--out", required=True)
    c.add_argument("--prs")
    c.add_argument("--itch")
    k = sub.add_parser("check")
    k.add_argument("snapshot")
    k.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    with open(a.registry, encoding="utf-8") as fh:
        reg = json.load(fh)
    if a.cmd == "collect":
        snap = collect(reg, a.prs, a.itch)
        with open(a.out, "w", encoding="utf-8") as fh:
            json.dump(snap, fh, indent=1)
        if not snap["collected"]:
            print("Every hook is OFF in studio/hooks.json: nothing was fetched")
            return 0
        print(f"{len(snap['pulls'])} pull requests, {len(snap['itch'])} itch pages, {len(snap['main'])} main histories")
        return 0
    with open(a.snapshot, encoding="utf-8") as fh:
        out = check(json.load(fh), reg)
    print(json.dumps(out, indent=1) if a.json else render(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
