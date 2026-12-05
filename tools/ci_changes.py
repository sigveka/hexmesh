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
Which CI a push gets (decision 0066; task 0215): ``record-only`` when
every changed file is a record (:data:`RECORDS`), else ``full``.  One
place for the rule: ``tests.yml``'s ``changes`` job and its ``tests
passed`` gate both run this script, and the tests read it.

    python3 tools/ci_changes.py --base origin/main      # prints the kind
    python3 tools/ci_changes.py --base origin/main --github-output
    python3 tools/ci_changes.py --record-tests           # the fast job's tests
    python3 tools/ci_changes.py --base origin/main --gate NEEDS_JSON

*base* is compared with ``HEAD`` from their merge base, so a push to
``next`` is judged on every commit ``main`` would gain by promotion.
``--gate`` takes the workflow's ``needs`` context as JSON and exits 1,
saying why, unless the jobs that ran and were skipped are right for the
kind it computes itself.
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import posixpath
import subprocess
import sys

#: decision 0066 point 1: the record files, and only these.  The list
#: grows only by a decision.
RECORDS = ("docs/decisions/*.md", "docs/tasks/*.md", "docs/integrations/*.md",
           "docs/RESEARCH.md", "CHANGELOG.md")
#: every test file that opens a record (decision 0066 point 2): the fast
#: job runs these.  tests/project/test_ci_changes.py keeps it complete.
RECORD_TESTS = ("tests/project/test_readme.py",)
RECORD_ONLY, FULL = "record-only", "full"
#: the jobs of tests.yml, by what a kind needs of them
ALWAYS = ("changes", "lint")
FULL_JOBS = ("typecheck", "suite")
FAST_JOBS = ("records",)


def is_record(path: str) -> bool:
    """*path* (repository-relative, ``/``-separated) is a record."""
    folder, name = posixpath.split(path)
    return any(posixpath.dirname(p) == folder and fnmatch.fnmatchcase(name, posixpath.basename(p))
               for p in RECORDS)


def classify(changes: list[tuple[str, str]]) -> str:
    """The kind of a push from its ``(status, path)`` changes (``git diff
    --name-status --no-renames``): record-only when every path is a record
    and none is deleted.  No changes is full: nothing to be sure of."""
    if not changes:
        return FULL
    ok = all(status[:1] in "AM" and is_record(path) for status, path in changes)
    return RECORD_ONLY if ok else FULL


def changes(base: str, run=subprocess.run) -> list[tuple[str, str]]:
    """``HEAD``'s changes since its merge base with *base*."""
    def git(*args: str) -> str:
        return run(["git", *args], capture_output=True, text=True, check=True,
                   encoding="utf-8").stdout
    mb = git("merge-base", base, "HEAD").strip()
    out = git("diff", "--name-status", "--no-renames", mb, "HEAD")
    return [(line.split("\t")[0], line.split("\t")[-1]) for line in out.splitlines() if line]


def gate(kind: str, needs: dict) -> list[str]:
    """What is wrong with the jobs' results (``needs.<job>.result``) for a
    push of *kind*; empty when the gate passes."""
    want = dict.fromkeys(ALWAYS, "success")
    want.update(dict.fromkeys(FULL_JOBS, "success" if kind == FULL else "skipped"))
    want.update(dict.fromkeys(FAST_JOBS, "skipped" if kind == FULL else "success"))
    bad = [f"{job}: {needs.get(job, {}).get('result', 'missing')}, wanted {result}"
           for job, result in want.items() if needs.get(job, {}).get("result") != result]
    said = needs.get("changes", {}).get("outputs", {}).get("kind")
    if said != kind:
        bad.append(f"the changes job said {said!r}; recomputed {kind!r}")
    return bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 tools/ci_changes.py",
                                 description="record-only or full CI for HEAD (decision 0066)")
    ap.add_argument("--base", help="the ref HEAD is compared with, e.g. origin/main")
    ap.add_argument("--github-output", action="store_true",
                    help="also write kind=… to $GITHUB_OUTPUT")
    ap.add_argument("--gate", metavar="NEEDS_JSON",
                    help="check the workflow's needs context for the kind")
    ap.add_argument("--record-tests", action="store_true",
                    help="print the tests the fast job runs, one per line")
    args = ap.parse_args(argv)
    if args.record_tests:
        print("\n".join(RECORD_TESTS))
        return 0
    if not args.base:
        ap.error("--base is needed")
    found = changes(args.base)
    kind = classify(found)
    print(f"{kind}: {len(found)} changed file(s) since the merge base with {args.base}")
    for status, path in found[:50]:
        print(f"  {status} {path}{'' if is_record(path) else '   (not a record)'}")
    if args.github_output:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8", newline="\n") as f:
            f.write(f"kind={kind}\n")
    if args.gate is not None:
        bad = gate(kind, json.loads(args.gate))
        for b in bad:
            print(f"gate: {b}", file=sys.stderr)
        print("tests passed: no" if bad else f"tests passed: yes ({kind})")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
