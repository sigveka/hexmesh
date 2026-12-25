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
Which CI a push gets (decisions 0066, 0071; tasks 0215, 0227):

- ``record-only`` when every changed file is a record (:data:`RECORDS`);
- ``docs`` when every changed file is a record or a user page
  (:data:`USER_PAGES`), and at least one is a user page;
- ``full`` otherwise.

One place for the rule: ``tests.yml``'s ``changes`` job and its ``tests
passed`` gate both run this script, and the tests read it.

    python3 tools/ci_changes.py --base origin/main      # prints the kind
    python3 tools/ci_changes.py --base origin/main --github-output
    python3 tools/ci_changes.py --record-tests           # the fast job's tests
    python3 tools/ci_changes.py --docs-tests             # the docs job's tests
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
import re
import subprocess
import sys

#: decision 0066 point 1: the record files, and only these.  The list
#: grows only by a decision.
RECORDS = ("docs/decisions/*.md", "docs/tasks/*.md", "docs/integrations/*.md",
           "docs/RESEARCH.md", "CHANGELOG.md")
#: every test file that opens a record (decision 0066 point 2): the fast
#: job runs these.  tests/project/test_ci_changes.py keeps it complete.
RECORD_TESTS = ("tests/project/test_readme.py", "tests/project/test_changelog_tasks.py")
#: decision 0071 point 1: the user pages.  ``**`` is any depth of folders.
#: Always full, even under these: ``docs/site/`` (the site's own layout and
#: style), and anything a decision doesn't list.
USER_PAGES = ("README.md", "CONTRIBUTING.md", "docs/*.md", "docs/guide/*.md",
              "docs/gallery/*.md", "docs/api/*.md", "validation/**/README.md",
              "docs/**/*.png", "docs/**/*.webp", "docs/**/*.svg")
NEVER_PAGES = ("docs/site/**",)
#: every test that reads a user page (decision 0071 point 4), as a file or
#: one test of a file that mostly doesn't (``file::test``): the docs job
#: runs these.  tests/project/test_ci_changes.py keeps it complete.  The
#: record tests are among them: a docs push may change records too.
DOCS_TESTS = (*RECORD_TESTS,
              "tests/project/test_diagrams.py", "tests/project/test_docs_checkout.py",
              "tests/project/test_docs_form.py", "tests/project/test_docs_site.py",
              "tests/project/test_first_simulation.py", "tests/project/test_gallery.py",
              "tests/project/test_issue_forms.py",
              "tests/project/test_dark_pictures.py",
              "tests/project/test_notebook.py",
              "tests/project/test_pcf_without_code.py",
              "tests/project/test_examples.py::test_guide_examples_table_matches_the_families",
              "tests/project/test_examples.py::test_family_tags_and_fittings_exist",
              "tests/project/test_api_headings.py",
              "tests/project/test_api_examples.py",
              "tests/agent/test_agent_schema.py::test_api_limits_table_matches_the_registry",
              "tests/agent/test_cli.py::test_the_chapter_s_outputs_are_the_snapshots",
              "tests/agent/test_cli.py::test_the_chapter_shows_output_before_the_agents_material",
              "tests/agent/test_cli.py::test_the_chapter_s_inputs_table_is_the_advisor_s",
              "tests/core/test_errors.py::test_api_lists_every_code",
              "tests/interchange/test_centrelines.py::test_the_guides_example_builds_as_it_says",
              "tests/interchange/test_centrelines.py::test_the_guides_vmtk_conversion_reads",
              "tests/validation_suite/test_validation_sheet.py",
              "tests/validation_suite/test_volunteer.py::"
              "test_the_page_teaches_only_the_validation_command")
RECORD_ONLY, DOCS, FULL = "record-only", "docs", "full"
#: the jobs of tests.yml, by what a kind needs of them
ALWAYS = ("changes", "lint")
FULL_JOBS = ("typecheck", "suite")
FAST_JOBS = ("records",)
DOCS_JOBS = ("docs-tests", "site")
#: run on a full push, but not in the gate's needs (decision 0083): the
#: gate neither waits for them nor reads them; tools/promote.py reports them
UNGATED_JOBS = ("macos",)


def is_record(path: str) -> bool:
    """*path* (repository-relative, ``/``-separated) is a record."""
    folder, name = posixpath.split(path)
    return any(posixpath.dirname(p) == folder and fnmatch.fnmatchcase(name, posixpath.basename(p))
               for p in RECORDS)


def _matches(path: str, pattern: str) -> bool:
    """*path* matches *pattern*, where ``*`` stays inside one folder and
    ``**/`` is any number of folders (none included)."""
    rx, i = "", 0
    while i < len(pattern):
        if pattern.startswith("**/", i):
            rx, i = rx + "(?:[^/]+/)*", i + 3
        elif pattern.startswith("**", i):
            rx, i = rx + ".*", i + 2
        elif pattern[i] == "*":
            rx, i = rx + "[^/]*", i + 1
        else:
            rx, i = rx + re.escape(pattern[i]), i + 1
    return re.fullmatch(rx, path) is not None


def is_user_page(path: str) -> bool:
    """*path* is a user page (decision 0071 point 1), and not under
    ``docs/site/``."""
    return (any(_matches(path, p) for p in USER_PAGES)
            and not any(_matches(path, p) for p in NEVER_PAGES))


def classify(changes: list[tuple[str, str]]) -> str:
    """The kind of a push from its ``(status, path)`` changes (``git diff
    --name-status --no-renames``): record-only when every path is a record,
    docs when every path is a record or a user page, and none is deleted.
    No changes is full: nothing to be sure of."""
    if not changes or any(status[:1] not in "AM" for status, _ in changes):
        return FULL
    if all(is_record(path) for _, path in changes):
        return RECORD_ONLY
    if all(is_record(path) or is_user_page(path) for _, path in changes):
        return DOCS
    return FULL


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
    want.update(dict.fromkeys(FAST_JOBS, "success" if kind == RECORD_ONLY else "skipped"))
    want.update(dict.fromkeys(DOCS_JOBS, "success" if kind == DOCS else "skipped"))
    bad = [f"{job}: {needs.get(job, {}).get('result', 'missing')}, wanted {result}"
           for job, result in want.items() if needs.get(job, {}).get("result") != result]
    said = needs.get("changes", {}).get("outputs", {}).get("kind")
    if said != kind:
        bad.append(f"the changes job said {said!r}; recomputed {kind!r}")
    return bad


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="python3 tools/ci_changes.py",
                                 description="record-only, docs or full CI for HEAD "
                                             "(decisions 0066, 0071)")
    ap.add_argument("--base", help="the ref HEAD is compared with, e.g. origin/main")
    ap.add_argument("--github-output", action="store_true",
                    help="also write kind=… to $GITHUB_OUTPUT")
    ap.add_argument("--gate", metavar="NEEDS_JSON",
                    help="check the workflow's needs context for the kind")
    ap.add_argument("--record-tests", action="store_true",
                    help="print the tests the fast job runs, one per line")
    ap.add_argument("--docs-tests", action="store_true",
                    help="print the tests the docs job runs, one per line")
    args = ap.parse_args(argv)
    if args.record_tests:
        print("\n".join(RECORD_TESTS))
        return 0
    if args.docs_tests:
        print("\n".join(DOCS_TESTS))
        return 0
    if not args.base:
        ap.error("--base is needed")
    found = changes(args.base)
    kind = classify(found)
    print(f"{kind}: {len(found)} changed file(s) since the merge base with {args.base}")
    for status, path in found[:50]:
        what = ("" if is_record(path) else "   (a user page)" if is_user_page(path)
                else "   (neither a record nor a user page)")
        print(f"  {status} {path}{what}")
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
