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
The fast CI paths for record-only and docs pushes (decisions 0066, 0071;
tasks 0215, 0227): ``tools/ci_changes.py`` says which kind a push is, the
``tests passed`` gate judges a run's skips, every test that opens a
record is in the fast job's list, and every test that reads a user page
in the docs job's.  ``tests.yml`` is read as text: no GitHub.
"""

import ast
import importlib.util
import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_spec = importlib.util.spec_from_file_location("ci_changes", ROOT / "tools" / "ci_changes.py")
cc = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cc)
WORKFLOW = ROOT / ".github" / "workflows" / "tests.yml"


def workflow_jobs() -> dict[str, dict]:
    """tests.yml's jobs: each one's ``name``, ``if`` and ``needs`` as
    written (a line reader: PyYAML isn't a dependency)."""
    text = WORKFLOW.read_text(encoding="utf-8").split("\njobs:\n", 1)[1]
    jobs: dict[str, dict] = {}
    for line in text.splitlines():
        if m := re.fullmatch(r"  ([\w-]+):\s*", line):
            jobs[m.group(1)] = {}
            current = jobs[m.group(1)]
        elif m := re.fullmatch(r"    (name|if|needs): (.+?)(?:\s+#.*)?", line):
            value = m.group(2).strip()
            if m.group(1) == "needs":
                value = [v.strip() for v in value.strip("[]").split(",")]
            current[m.group(1)] = value
    return jobs


# --- which pushes are record-only ---------------------------------------------

@pytest.mark.parametrize("path", [
    "docs/decisions/0066-ci-fast-path.md", "docs/decisions/README.md",
    "docs/tasks/0215-ci-fast-path-for-records.md", "docs/tasks/README.md",
    "docs/integrations/essens.md", "docs/RESEARCH.md", "CHANGELOG.md"])
def test_each_kind_of_record_alone_is_record_only(path):
    assert cc.classify([("M", path)]) == cc.RECORD_ONLY
    assert cc.classify([("A", path)]) == cc.RECORD_ONLY


@pytest.mark.parametrize("path", [
    "README.md", "API.md", "CONTRIBUTING.md", "DESIGN.md", "docs/GUIDE.md",
    "docs/guide/install.md", "docs/gallery/features.md", "docs/site.py",
    "docs/site/hexmesh.css", "essens.yaml", ".github/workflows/tests.yml",
    "validation/stenosis/README.md", "hexmesh/__init__.py",
    "docs/tasks/sub/x.md", "docs/tasks/notes.txt", "docs/CHANGELOG.md",
    "docs/RESEARCH.md.orig"])
def test_one_non_record_makes_it_more_than_record_only(path):
    """Docs for a user page (decision 0071), full for the rest."""
    assert not cc.is_record(path)
    kind = cc.classify([("M", "docs/tasks/README.md"), ("M", path)])
    assert kind == (cc.DOCS if cc.is_user_page(path) else cc.FULL)
    assert kind != cc.RECORD_ONLY


@pytest.mark.parametrize("changes", [
    [("D", "docs/tasks/0001-old.md")],                                  # a deletion
    [("D", "docs/notes.md"), ("A", "docs/tasks/0300-notes.md")],      # a rename into tasks
    [("D", "docs/tasks/0300-notes.md"), ("A", "docs/notes.md")],      # a rename out
    [("D", "docs/tasks/a.md"), ("A", "docs/tasks/b.md")],             # within: a deletion still
    [("T", "CHANGELOG.md")],                                           # a type change
    [],                                                                # nothing to judge
])
def test_deletions_renames_and_nothing_are_full(changes):
    assert cc.classify(changes) == cc.FULL


def test_changes_reads_git_from_the_merge_base(tmp_path):
    """A real repository: a commit on ``main``, two on a branch."""
    def git(*a):
        return subprocess.run(["git", *a], cwd=tmp_path, check=True, capture_output=True,
                              text=True).stdout
    git("init", "-q", "-b", "main")
    git("config", "user.email", "t@example.com")
    git("config", "user.name", "t")
    (tmp_path / "CHANGELOG.md").write_text("a\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("a\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "base")
    git("checkout", "-qb", "next")
    (tmp_path / "CHANGELOG.md").write_text("b\n", encoding="utf-8")
    git("commit", "-qam", "record")
    (tmp_path / "docs" / "tasks").mkdir(parents=True)
    (tmp_path / "docs" / "tasks" / "0001-x.md").write_text("x\n", encoding="utf-8")
    git("add", ".")
    git("commit", "-qm", "another record")

    def run(argv, **kw):
        return subprocess.run(argv, cwd=tmp_path, **kw)
    found = cc.changes("main", run=run)
    assert sorted(found) == [("A", "docs/tasks/0001-x.md"), ("M", "CHANGELOG.md")]
    assert cc.classify(found) == cc.RECORD_ONLY


# --- which pushes are docs (decision 0071 point 1) -----------------------------

@pytest.mark.parametrize("path", [
    "README.md", "CONTRIBUTING.md", "docs/WHY.md", "docs/guide/networks.md",
    "docs/gallery/tee.md", "validation/README.md", "validation/stenosis/README.md",
    "docs/gallery/img/tee.png", "docs/badges/version.svg", "docs/tasks/img/0226-hero-dark.png",
    "docs/guide/img/x.webp"])
def test_a_user_page_makes_it_docs(path):
    assert cc.is_user_page(path) and not cc.is_record(path)
    assert cc.classify([("M", path)]) == cc.DOCS
    assert cc.classify([("M", path), ("A", "docs/tasks/0227-ci-docs-tier.md")]) == cc.DOCS


@pytest.mark.parametrize("path", [
    "docs/site/oh-mark.svg", "docs/site/hexmesh.css", "docs/site.py", "docs/gallery/build.py",
    "API.md", "validation/stenosis/RESULTS.md", "validation/VOLUNTEERS.md",
    "validation/stenosis/results.json", "docs/guide/deeper/x.md", "tests/project/test_readme.py",
    ".github/workflows/site-build.yml", "pyproject.toml", "essens.yaml"])
def test_beside_a_user_page_these_make_it_full(path):
    assert not cc.is_user_page(path)
    assert cc.classify([("M", "README.md"), ("M", path)]) == cc.FULL


def test_a_deleted_user_page_is_full():
    assert cc.classify([("D", "docs/guide/networks.md")]) == cc.FULL


# --- the gate ------------------------------------------------------------------

def needs(kind, **results):
    full = kind == cc.FULL
    out = {"changes": {"result": "success", "outputs": {"kind": kind}},
           "lint": {"result": "success", "outputs": {}},
           "typecheck": {"result": "success" if full else "skipped", "outputs": {}},
           "suite": {"result": "success" if full else "skipped", "outputs": {}},
           "records": {"result": "success" if kind == cc.RECORD_ONLY else "skipped", "outputs": {}},
           "docs-tests": {"result": "success" if kind == cc.DOCS else "skipped", "outputs": {}},
           "site": {"result": "success" if kind == cc.DOCS else "skipped", "outputs": {}}}
    for job, result in results.items():
        out[job]["result"] = result
    return out


@pytest.mark.parametrize("kind", [cc.FULL, cc.RECORD_ONLY, cc.DOCS])
def test_the_gate_passes_the_right_jobs(kind):
    assert cc.gate(kind, needs(kind)) == []


@pytest.mark.parametrize("kind, job, result", [
    (cc.FULL, "suite", "failure"), (cc.FULL, "suite", "cancelled"),
    (cc.FULL, "suite", "skipped"),            # a skip on a full push
    (cc.FULL, "typecheck", "skipped"), (cc.FULL, "lint", "failure"),
    (cc.FULL, "changes", "failure"),
    (cc.RECORD_ONLY, "records", "failure"), (cc.RECORD_ONLY, "records", "skipped"),
    (cc.RECORD_ONLY, "lint", "cancelled"),
    (cc.RECORD_ONLY, "suite", "success"),     # ran when it shouldn't: the kinds disagree
    (cc.DOCS, "site", "failure"), (cc.DOCS, "site", "skipped"),   # the gate waits for the site
    (cc.DOCS, "docs-tests", "failure"), (cc.DOCS, "records", "success"),
    (cc.RECORD_ONLY, "site", "success"), (cc.FULL, "docs-tests", "success"),
])
def test_the_gate_fails_anything_else(kind, job, result):
    assert any(line.startswith(f"{job}: {result}") for line in cc.gate(kind, needs(kind, **{job: result})))


def test_the_gate_recomputes_the_kind():
    """The changes job said record-only (and the matrix was skipped), but the
    diff is full: the gate fails."""
    bad = cc.gate(cc.FULL, needs(cc.RECORD_ONLY))
    assert "the changes job said 'record-only'; recomputed 'full'" in bad
    assert any(b.startswith("suite: skipped") for b in bad)


def test_the_gate_cli_reads_the_needs_json(monkeypatch, capsys):
    monkeypatch.setattr(cc, "changes", lambda base: [("M", "CHANGELOG.md")])
    assert cc.main(["--base", "origin/main", "--gate", json.dumps(needs(cc.RECORD_ONLY))]) == 0
    assert "tests passed: yes (record-only)" in capsys.readouterr().out
    assert cc.main(["--base", "origin/main", "--gate", json.dumps(needs(cc.FULL))]) == 1


# --- the workflow uses the script --------------------------------------------

def test_the_workflow_wires_the_kinds():
    jobs = workflow_jobs()
    assert set(jobs) == {*cc.ALWAYS, *cc.FULL_JOBS, *cc.FAST_JOBS, *cc.DOCS_JOBS,
                         *cc.UNGATED_JOBS, "gate"}
    assert jobs["gate"]["name"] == "tests passed" and jobs["gate"]["if"] == "always()"
    assert set(jobs["gate"]["needs"]) == {*cc.ALWAYS, *cc.FULL_JOBS, *cc.FAST_JOBS, *cc.DOCS_JOBS}
    for job in cc.DOCS_JOBS:
        assert jobs[job]["if"] == "needs.changes.outputs.kind == 'docs'", job
    for job in (*cc.FULL_JOBS, *cc.UNGATED_JOBS):
        assert jobs[job]["if"].startswith("needs.changes.outputs.kind == 'full'"), job
    for job in cc.FAST_JOBS:
        assert jobs[job]["if"] == "needs.changes.outputs.kind == 'record-only'", job
    assert "if" not in jobs["lint"] and "if" not in jobs["changes"]
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "tools/ci_changes.py --record-tests" in text
    assert "tools/ci_changes.py --docs-tests" in text
    assert text.count("tools/ci_changes.py --base") == 2          # the changes job, the gate


def test_macos_runs_on_a_full_push_outside_the_gate():
    """Decision 0083, task 0264: the gate neither needs macOS nor waits for
    it, a cancelled job included; the gated matrix has no macOS; the macOS
    job runs the suite's install and test, on both Pythons, and its name
    starts as promote.py's MACOS does."""
    jobs = workflow_jobs()
    assert "macos" not in jobs["gate"]["needs"]
    text = WORKFLOW.read_text(encoding="utf-8")
    body = lambda job: text.split(f"\n  {job}:\n", 1)[1].split("\n\n  ", 1)[0]   # noqa: E731
    suite, mac = body("suite"), body("macos")
    assert re.search(r"os: \[ubuntu-latest, windows-latest\]", suite)
    assert "runs-on: macos-latest" in mac and 'python: ["3.11", "3.x"]' in mac
    for step in ('run: python -m pip install -e ".[dev,study]"', "run: python -m pytest -q"):
        assert step in suite and step in mac, step
    spec = importlib.util.spec_from_file_location("promote", ROOT / "tools" / "promote.py")
    promote = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(promote)
    assert jobs["macos"]["name"].startswith(promote.MACOS)


def test_the_gate_s_name_is_promote_s():
    spec = importlib.util.spec_from_file_location("promote", ROOT / "tools" / "promote.py")
    promote = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(promote)
    jobs = workflow_jobs()
    assert jobs["gate"]["name"] == promote.GATE


# --- every test that opens a record runs on a record-only push ------------------

#: How a test file is judged to open a record: a string in its code (not a
#: docstring, not a comment) naming a record (CHANGELOG, RESEARCH,
#: docs/decisions, docs/tasks, docs/integrations), or the strings "docs"
#: and a record folder's name in one file (a path built with /), or a
#: recursive *.md glob.  A test that opens a record another way (following
#: links, as test_readme's link check does) is listed by hand.
MARK = re.compile(r"CHANGELOG|RESEARCH|docs/(?:decisions|tasks|integrations)\b")
FOLDERS = {"decisions", "tasks", "integrations"}
#: flagged, but opens no record: why
EXEMPT = {
    "tests/project/test_architecture.py": "cites decisions in its failure messages",
    "tests/project/test_local_check.py": "'CHANGELOG.md' is a fake staged file name, never opened",
    "tests/project/test_ci_changes.py": "record paths as data for the classification",
    "tests/project/test_docs_site.py": "record paths as data: the sitemap leaves them out; "
                                       "never opened",
    "tests/project/test_dark_pictures.py": "record folders as data, to leave them out; "
                                           "never opened",
}


def _strings(tree: ast.AST) -> list[str]:
    docstrings = {id(n.body[0].value) for n in ast.walk(tree)
                  if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
                  and n.body and isinstance(n.body[0], ast.Expr)
                  and isinstance(n.body[0].value, ast.Constant)}
    return [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docstrings]


def _md_rglob(tree: ast.AST) -> bool:
    return any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
               and n.func.attr == "rglob" and n.args and isinstance(n.args[0], ast.Constant)
               and str(n.args[0].value).endswith(".md") for n in ast.walk(tree))


def opens_a_record(path: Path) -> bool:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    strings = _strings(tree)
    return (any(MARK.search(s) for s in strings) or ("docs" in strings and bool(FOLDERS & set(strings)))
            or _md_rglob(tree))


def flagged() -> set[str]:
    return {p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "tests").rglob("*.py"))
            if opens_a_record(p)}


def test_every_test_that_opens_a_record_is_in_the_fast_job():
    missing = flagged() - set(cc.RECORD_TESTS) - set(EXEMPT)
    assert not missing, ("these tests read a record: add them to tools/ci_changes.py's "
                         "RECORD_TESTS, or to EXEMPT here with the reason")


def test_the_lists_are_not_stale():
    found = flagged()
    assert set(EXEMPT) <= found, "an exemption no longer needed"
    assert all((ROOT / t).is_file() for t in cc.RECORD_TESTS)
    assert set(cc.RECORD_TESTS) & set(EXEMPT) == set()


def test_the_check_finds_a_planted_reader(tmp_path):
    for i, code in enumerate(['(ROOT / "CHANGELOG.md").read_text()',
                              'ROOT / "docs" / "tasks" / "README.md"',
                              'list((ROOT / "docs").rglob("*.md"))']):
        f = tmp_path / f"t{i}.py"
        f.write_text(f'"""Reads docs/tasks in the docstring only."""\nx = {code}\n', encoding="utf-8")
        assert opens_a_record(f), code
    quiet = tmp_path / "quiet.py"
    quiet.write_text('"""See docs/tasks/0215 and CHANGELOG."""\n# CHANGELOG\nx = 1\n', encoding="utf-8")
    assert not opens_a_record(quiet)


# --- the site is built in one place (task 0227) -----------------------------------

def test_the_site_build_is_defined_once():
    """``site-build.yml`` holds the build; ``docs.yml`` and a docs push in
    ``tests.yml`` call it, with the secret, and neither builds itself."""
    flows = ROOT / ".github" / "workflows"
    build = (flows / "site-build.yml").read_text(encoding="utf-8")
    assert "workflow_call:" in build and "python docs/site.py" in build
    for name in ("docs.yml", "tests.yml"):
        text = (flows / name).read_text(encoding="utf-8")
        assert "uses: ./.github/workflows/site-build.yml" in text, name
        assert "secrets: inherit" in text, name
        code = "\n".join(line.split("#", 1)[0] for line in text.splitlines())   # comments out
        assert "docs/site.py" not in code and "ESSENS_VERSION:" not in code, name


# --- every test that reads a user page runs on a docs push ------------------------

#: How a test file is judged to read a user page: a string in its code (not a
#: docstring) naming one (README, CONTRIBUTING, a docs/*.md page by name, a
#: page under docs/guide or docs/gallery), or "docs" and "guide" or "gallery"
#: in one file (a path built with /).  The same reader as the records', with
#: the user pages' names.
PAGE = re.compile(r"(?:^|/)(?:README|CONTRIBUTING|GUIDE|WHY|GALLERY|FEATURES|APPLICATIONS"
                  r"|VALIDATION)\.md\b|docs/(?:guide|gallery)\b")
PAGE_FOLDERS = {"guide", "gallery"}
#: flagged, but reads no user page: why
PAGE_EXEMPT = {
    "tests/project/test_ci_changes.py": "page paths as data for the classification",
    "tests/project/test_local_check.py": "README.md is a fake staged file name, never opened",
    "tests/project/test_install.py": "checks README.md is in the sdist; doesn't read it",
    "tests/validation_suite/test_validation_cli.py": "names a README in show's output, and reads "
                                                     "the README the bundle writes",
    "tests/project/test_architecture.py": "docs/gallery as a tree of Python whose writes it checks",
    "tests/validation_suite/test_validation_meta.py": "runs docs/gallery's Python, reads no page",
    "tests/project/test_traffic.py": "reads the README tools/traffic.py writes into a tmp_path",
}


def reads_a_user_page(path: Path) -> bool:
    strings = _strings(ast.parse(path.read_text(encoding="utf-8")))
    return (any(PAGE.search(s) for s in strings)
            or ("docs" in strings and bool(PAGE_FOLDERS & set(strings))))


def page_flagged() -> set[str]:
    return {p.relative_to(ROOT).as_posix() for p in sorted((ROOT / "tests").rglob("*.py"))
            if reads_a_user_page(p)}


def _docs_files() -> set[str]:
    """``DOCS_TESTS``'s files; an entry naming one test (``file::test``)
    counts for its file: it was picked because the rest of the file reads
    no page."""
    return {t.split("::")[0] for t in cc.DOCS_TESTS}


def test_every_test_that_reads_a_user_page_is_in_the_docs_job():
    missing = page_flagged() - _docs_files() - set(PAGE_EXEMPT)
    assert not missing, ("these tests read a user page: add them to tools/ci_changes.py's "
                         "DOCS_TESTS, or to PAGE_EXEMPT here with the reason")


def test_the_docs_lists_are_not_stale():
    found = page_flagged()
    assert set(PAGE_EXEMPT) <= found, "an exemption no longer needed"
    assert set(cc.RECORD_TESTS) <= set(cc.DOCS_TESTS), "a docs push may change records too"
    assert _docs_files() & set(PAGE_EXEMPT) == set()
    for t in cc.DOCS_TESTS:
        file, _, test = t.partition("::")
        assert (ROOT / file).is_file(), t
        assert not test or re.search(rf"^def {test}\(", (ROOT / file).read_text(encoding="utf-8"),
                                     re.M), t


def test_the_page_check_finds_a_planted_reader(tmp_path):
    for i, code in enumerate(['(ROOT / "README.md").read_text()',
                              'ROOT / "docs" / "guide" / "networks.md"',
                              '(ROOT / "docs/WHY.md").read_text()']):
        f = tmp_path / f"t{i}.py"
        f.write_text(f'"""Reads README.md in the docstring only."""\nx = {code}\n', encoding="utf-8")
        assert reads_a_user_page(f), code
    quiet = tmp_path / "quiet.py"
    quiet.write_text('"""About README.md and docs/guide."""\nx = 1\n', encoding="utf-8")
    assert not reads_a_user_page(quiet)


WEEKLY = ROOT / ".github" / "workflows" / "gmsh-newest.yml"


def test_the_weekly_newest_gmsh_run_never_gates():
    """Task 0260: the weekly run on gmsh's newest release is a workflow of
    its own, on a schedule and by hand only, so neither the gate nor
    ``tools/promote.py`` waits for it."""
    text = WEEKLY.read_text(encoding="utf-8")
    on = text.split("\non:\n", 1)[1].split("\n\n", 1)[0]
    triggers = re.findall(r"^  (\w+):", on, re.M)
    assert triggers == ["schedule", "workflow_dispatch"]
    assert re.search(r'cron: "\d+ \d+ \* \* 1"', on), "once a week, on Mondays"
    for gating in (WORKFLOW, ROOT / "tools" / "promote.py", ROOT / "tools" / "ci_changes.py"):
        assert "gmsh-newest" not in gating.read_text(encoding="utf-8"), gating.name
    assert "pip install --pre --upgrade gmsh" in text
    assert "OCC version" in text and "GITHUB_STEP_SUMMARY" in text
    assert "python -m pytest -q -rfE" in text
