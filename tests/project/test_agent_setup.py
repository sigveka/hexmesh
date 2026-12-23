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
The agent setup (decision 0081; task 0257): every skill under
``.claude/skills/`` has the frontmatter Claude Code lists it by; every
``tools/`` command, skill and link that a skill or ``CLAUDE.md`` names
exists; ``.claude/settings.json`` allows only read-only commands;
``CLAUDE.md`` holds no path or rule of one machine, which go to the
git-ignored ``CLAUDE.local.md``; ``tools/ci_changes.py`` runs everything
for a change to them.
"""

import importlib.util
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
SKILLS = ROOT / ".claude" / "skills"
SKILL_NAMES = ("coding-session", "design-session", "pre-push", "push-and-promote",
               "integration-note")
CLAUDE_MD = ROOT / "CLAUDE.md"
_spec = importlib.util.spec_from_file_location("md_links", ROOT / "tools" / "md_links.py")
md_links = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(md_links)
_cc = importlib.util.spec_from_file_location("ci_changes", ROOT / "tools" / "ci_changes.py")
ci_changes = importlib.util.module_from_spec(_cc)
_cc.loader.exec_module(ci_changes)

#: decision 0081 point 4: commands that change nothing, and the version flags
READ_ONLY = {"Bash(git status:*)", "Bash(gh run list:*)", "Bash(gh run view:*)", "Bash(ls:*)", "Bash(cat:*)",
             "Bash(grep:*)", "Bash(python3 --version)", "Bash(git --version)",
             "Bash(gh --version)", "Bash(gmsh --version)", "Bash(essens --version)",
             "Bash(docker --version)"}
#: what marks a path or rule of one machine
MACHINE = re.compile(r"/home/|/Users/|[A-Z]:\\\\|~/|/tmp/|pkill|killall|scratchpad|"
                     r"Disk space|OneDrive|-i 120")


def frontmatter(path: Path) -> dict[str, str] | None:
    """A SKILL.md's ``---`` block as ``key: value`` pairs, or None."""
    m = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
    if not m:
        return None
    return dict(line.split(": ", 1) for line in m.group(1).splitlines() if ": " in line)


def skill_problems(skills: Path) -> list[str]:
    bad = []
    for d in sorted(p for p in skills.iterdir() if p.is_dir()):
        f = d / "SKILL.md"
        meta = frontmatter(f) if f.is_file() else None
        if meta is None:
            bad.append(f"{d.name}: no SKILL.md with frontmatter")
        elif meta.get("name") != d.name or len(meta.get("description", "")) < 20:
            bad.append(f"{d.name}: frontmatter needs name: {d.name} and a description")
    return bad


def named(path: Path) -> list[str]:
    """The ``tools/…`` files and ``.claude/skills/<name>`` folders *path*
    names (repository paths)."""
    text = path.read_text(encoding="utf-8")
    return sorted(set(re.findall(r"\btools/[\w/.-]*\w", text))
                  | set(re.findall(r"\.claude/skills/[\w-]+", text)))


def test_the_five_skills_and_their_frontmatter():
    assert sorted(p.name for p in SKILLS.iterdir() if p.is_dir()) == sorted(SKILL_NAMES)
    assert skill_problems(SKILLS) == []


def test_a_planted_skill_without_frontmatter_fails(tmp_path):
    (tmp_path / "bare").mkdir()
    (tmp_path / "bare" / "SKILL.md").write_text("Run a script.\n", encoding="utf-8")
    (tmp_path / "named").mkdir()
    (tmp_path / "named" / "SKILL.md").write_text(
        "---\nname: other\ndescription: a description long enough\n---\n", encoding="utf-8")
    assert skill_problems(tmp_path) == [
        "bare: no SKILL.md with frontmatter",
        "named: frontmatter needs name: named and a description"]


@pytest.mark.parametrize("path", [CLAUDE_MD, *sorted(SKILLS.glob("*/SKILL.md"))],
                         ids=lambda p: p.relative_to(ROOT).as_posix())
def test_every_named_tool_skill_and_link_exists(path):
    for rel in named(path):
        assert (ROOT / rel).exists(), f"{path.name} names {rel}, which doesn't exist"
    assert md_links.broken(path, ROOT) == []


def test_the_push_skill_says_first_it_is_for_the_maintainer():
    text = (SKILLS / "push-and-promote" / "SKILL.md").read_text(encoding="utf-8")
    body = text.split("\n---\n", 1)[1].strip()
    assert body.startswith("**For the maintainer only.**") and "pull request" in body
    assert "OK" in body and "tools/promote.py" in body and "-i 120" in body


def test_the_allow_list_is_read_only():
    data = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert set(data) == {"permissions"} and set(data["permissions"]) == {"allow"}
    allow = data["permissions"]["allow"]
    assert len(allow) == len(set(allow)) and set(allow) <= READ_ONLY, set(allow) - READ_ONLY
    assert not any("/" in a or "~" in a for a in allow)


def test_the_allow_list_has_no_command_that_writes_with_output():
    """``git log``, ``diff`` and ``show`` take ``--output=<file>`` (design answer, task 0257)."""
    allow = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
    for cmd in ("git log", "git diff", "git show"):
        assert not any(a.startswith(f"Bash({cmd}") for a in allow["permissions"]["allow"]), cmd


def test_claude_md_holds_nothing_of_one_machine():
    text = CLAUDE_MD.read_text(encoding="utf-8")
    assert MACHINE.findall(text) == []
    assert "push-and-promote" in text and "--before-push" in text


def test_the_machine_rules_file_is_git_ignored():
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "CLAUDE.local.md" in lines and ".claude/settings.local.json" in lines


@pytest.mark.parametrize("path", ["CLAUDE.md", ".claude/settings.json",
                                  ".claude/skills/pre-push/SKILL.md"])
def test_a_change_to_the_agent_setup_runs_everything(path):
    assert ci_changes.classify([("M", path)]) == ci_changes.FULL
    assert not ci_changes.is_record(path) and not ci_changes.is_user_page(path)
