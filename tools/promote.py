#        _.-------._
#    .-''     |     ''-.
#  .'  \      |      /  '.     _                                         _
# /     +-----+-----+     \   | |__   ___  __  __  _ __ ___   ___  ___  | |__
# |     |     |     |     |   | '_ \ / _ \ \ \/ / | '_ ` _ \ / _ \/ __| | '_ \
# |-----+-----+-----+-----|   | | | |  __/  >  <  | | | | | |  __/\__ \ | | | |
# |     |     |     |     |   |_| |_|\___| /_/\_\ |_| |_| |_|\___||___/ |_| |_|
# \     +-----+-----+     /
#  '.  /      |      \  .'    structured all-hex meshes for pipe networks
#    '-..     |     ..-'
#        '---------'
#
"""
Move ``main`` to a commit CI has passed (decision 0052; task 0156).
From the repository root::

    git push origin HEAD:next                 # CI runs on next
    gh run watch                              # wait for it
    python3 tools/promote.py <sha>            # main moves to <sha>
    python3 tools/promote.py <sha> --dry-run  # the checks only
    python3 tools/promote.py <sha> --release  # a release: macOS green too

It refuses, and says why, unless:
- the newest ``tests`` run on *sha* has every job green: succeeded, or
  skipped in a run whose ``tests passed`` gate succeeded (a record-only
  or docs push, decisions 0066, 0071);
- *sha* is ``origin/main`` or a descendant of it (a fast-forward).

The macOS jobs don't count (decision 0083; task 0264): once the gate
has succeeded, a run whose macOS jobs failed, were cancelled or are
still waiting for a runner is promoted, and each such job is printed.
A failure says to open a task.  ``--release`` counts them as any other
job: the run must be completed with macOS green (docs/RELEASING.md).

Then it runs ``git push origin <sha>:refs/heads/main``.  It needs ``git``
and ``gh`` (logged in); it never forces a push.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys

WORKFLOW = "tests.yml"
#: the job that judges a run's skips (decision 0066; tools/ci_changes.py)
GATE = "tests passed"
#: the job that only one kind of push runs, by the start of its name
#: (tests.yml; tools/ci_changes.py); a run with neither is full
KIND_JOBS = {"records (": "record-only", "docs (": "docs"}
#: the start of the macOS jobs' names (tests.yml's ``macos`` job): outside
#: the gate, so outside promotion (decision 0083)
MACOS = "macos-"


class Refused(Exception):
    """A check failed: the message says which and what to do."""


def _run(argv: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(argv, capture_output=True, text=True, encoding="utf-8")


def _out(run, argv: list[str]) -> str:
    r = run(argv)
    if r.returncode != 0:
        raise Refused(f"{' '.join(argv[:3])} failed: {(r.stderr or r.stdout).strip()}")
    return r.stdout.strip()


def resolve(sha: str, run=_run) -> str:
    """*sha* as a full commit hash."""
    r = run(["git", "rev-parse", "--verify", "--quiet", f"{sha}^{{commit}}"])
    if r.returncode != 0 or not r.stdout.strip():
        raise Refused(f"{sha!r} isn't a commit here; git fetch first?")
    return r.stdout.strip()


def macos_notes(jobs: list[dict]) -> list[str]:
    """A line for each macOS job that didn't succeed (or wasn't skipped)."""
    says = {"failure": "failed: open a task (decision 0083)",
            "cancelled": "cancelled: no runner (or stopped by hand)",
            "timed_out": "timed out: open a task if it repeats"}
    return [f"{j['name']}: " + says.get(j["conclusion"], j["conclusion"] or f"still {j['status']}")
            + ", not counted for main" for j in jobs
            if j["name"].startswith(MACOS) and j["conclusion"] not in ("success", "skipped")]


def newest_run(sha: str, run=_run, release: bool = False) -> dict:
    """The newest ``tests`` run on *sha*, with every job green; the macOS
    jobs only for a *release*."""
    runs = json.loads(_out(run, ["gh", "run", "list", "--workflow", WORKFLOW, "--commit", sha,
                                 "--limit", "20", "--json",
                                 "databaseId,status,conclusion,createdAt,headBranch,event"]))
    if not runs:
        raise Refused(f"no {WORKFLOW} run on {sha[:7]}: push it to next first "
                      f"(git push origin {sha[:7]}:next), then gh run watch")
    latest = max(runs, key=lambda r: r["createdAt"])
    rid = latest["databaseId"]
    completed = latest["status"] == "completed"
    jobs = (json.loads(_out(run, ["gh", "run", "view", str(rid), "--json", "jobs"]))["jobs"]
            if completed or not release else [])
    gated = any(j["name"] == GATE and j["conclusion"] == "success" for j in jobs)
    # a run still going counts only for its macOS jobs, once the gate has passed
    if not completed and (release or not gated):
        raise Refused(f"run {rid} on {sha[:7]} is {latest['status']}: gh run watch {rid}, "
                      "then promote again")
    counted = [j for j in jobs if release or not j["name"].startswith(MACOS)]
    ok = ("success", "skipped") if gated else ("success",)
    bad = [f"{j['name']}: {j['conclusion'] or j['status']}" for j in counted
           if j["conclusion"] not in ok]
    # the run's own conclusion includes macOS: past the gate, the jobs judge
    if not counted or bad or (latest["conclusion"] != "success" and (release or not gated)):
        raise Refused(f"run {rid} on {sha[:7]} isn't green ({latest['conclusion']}): "
                      + ("; ".join(bad) or "no jobs") + f".  See gh run view {rid}"
                      + ("; a release needs macOS green too: rerun it (gh run rerun "
                         f"{rid} --failed)" if release else ""))
    notes = [] if release else macos_notes(jobs)
    jobs = counted
    ran = sum(j["conclusion"] == "success" for j in jobs)
    kind = next((k for start, k in KIND_JOBS.items() for j in jobs
                 if j["name"].startswith(start) and j["conclusion"] == "success"), "full")
    return {**latest, "jobs": ran, "skipped": len(jobs) - ran, "kind": kind, "macos": notes}


def fast_forward(sha: str, run=_run) -> str:
    """``origin/main`` (fetched now), if *sha* is it or descends from it."""
    _out(run, ["git", "fetch", "--quiet", "origin", "main"])
    main = _out(run, ["git", "rev-parse", "origin/main"])
    if run(["git", "merge-base", "--is-ancestor", main, sha]).returncode != 0:
        raise Refused(f"{sha[:7]} doesn't descend from origin/main ({main[:7]}): "
                      "rebase it on origin/main and push it to next again")
    return main


def promote(sha: str, dry_run: bool = False, run=_run, release: bool = False) -> list[str]:
    """Check *sha* and, unless *dry_run*, push it to ``main``.  Returns
    what was found and done; raises :class:`Refused`.  A *release* needs
    the macOS jobs green too."""
    full = resolve(sha, run)
    green = newest_run(full, run, release)
    main = fast_forward(full, run)
    lines = [f"{full[:7]}: run {green['databaseId']} ({green['headBranch']}, "
             f"{green['event']}) green, a {green['kind']} run, {green['jobs']} jobs"
             + (f", {green['skipped']} skipped" if green["skipped"] else "")
             + (", macOS included (a release)" if release else ""),
             *green["macos"],
             f"origin/main {main[:7]} -> {full[:7]}: "
             + ("already there" if main == full else "a fast-forward")]
    if main == full:
        return lines
    if dry_run:
        return lines + [f"dry run: would git push origin {full[:7]}:refs/heads/main"]
    _out(run, ["git", "push", "origin", f"{full}:refs/heads/main"])
    return lines + [f"pushed: main is {full[:7]}"]


def main(argv=None, run=_run) -> int:
    ap = argparse.ArgumentParser(prog="python3 tools/promote.py",
                                 description="Move main to a commit CI has passed.",
                                 epilog=__doc__.split("::\n\n", 1)[1].split("\n\n", 1)[0],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("sha", help="the commit, as CI ran it on next")
    ap.add_argument("--dry-run", action="store_true", help="check only; don't push")
    ap.add_argument("--release", action="store_true",
                    help="a commit to tag: the macOS jobs must be green too (docs/RELEASING.md)")
    args = ap.parse_args(argv)
    try:
        print("\n".join(promote(args.sha, args.dry_run, run, args.release)))
    except Refused as e:
        print(f"refused: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
