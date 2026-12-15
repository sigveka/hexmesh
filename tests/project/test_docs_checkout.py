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
Validation runs from a source checkout (decision 0054, task 0170): every
page shown to people that gives a ``validation`` command says, before
the first one, that it needs a clone of the repository; the pages about
running validation say why a ``pip install`` isn't enough, and how the
commands read on Windows.  A text check, like the README tests.
"""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

#: a validation command: the front door, the volunteer CLI, a case's driver
COMMAND = re.compile(r"\b(?:python3?|py) -m validation\b|\bvalidation\.volunteer\b"
                     r"|\bvalidation/[\w/]+/run\.py\b")
CHECKOUT = re.compile(r"\bclone\b|\bcheckout\b", re.I)
#: the pages people read (not the design notes, tasks or the integrations log)
PAGES = sorted({ROOT / "README.md", ROOT / "API.md", ROOT / "CONTRIBUTING.md",
                ROOT / "docs" / "GALLERY.md", *(ROOT / "docs" / "guide").glob("*.md"),
                *(ROOT / "docs" / "api").glob("*.md"),
                *(ROOT / "docs" / "gallery").glob("*.md"),
                *(ROOT / "validation").glob("*.md"),
                *(ROOT / "validation").glob("*/README.md"),
                *(ROOT / "validation" / "exports").glob("*/README.md")})
#: the pages about running validation: they say why, and how on Windows
SETUP = ("validation/README.md", "validation/VOLUNTEERS.md")


def shown(path: Path) -> str:
    """The page as people see it: without HTML comments."""
    return re.sub(r"<!--.*?-->", "", path.read_text(encoding="utf-8"), flags=re.S)


def before_first_command(text: str) -> str | None:
    """The text before the first validation command (its line included),
    or None for a page without one."""
    m = COMMAND.search(text)
    if not m:
        return None
    end = text.find("\n", m.end())
    return text[:end if end >= 0 else len(text)]


def test_pages_with_commands_are_found():
    """So the check below can't pass by finding nothing."""
    with_commands = [p for p in PAGES if COMMAND.search(shown(p))]
    names = {p.relative_to(ROOT).as_posix() for p in with_commands}
    # the README shows none since task 0250: it links the setup pages
    assert {*SETUP, "validation/poiseuille/README.md",
            "validation/exports/su2/README.md"} <= names
    assert len(with_commands) >= 20


@pytest.mark.parametrize("page", PAGES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_the_checkout_comes_before_the_first_command(page):
    head = before_first_command(shown(page))
    if head is None:
        pytest.skip("no validation command")
    assert CHECKOUT.search(head), (
        f"{page.relative_to(ROOT)} shows a validation command before saying it needs a clone "
        f"of the repository: {COMMAND.search(head).group(0)!r}")


@pytest.mark.parametrize("rel", SETUP)
def test_setup_pages_say_why_and_how_on_windows(rel):
    text = shown(ROOT / rel)
    head = before_first_command(text)
    assert "pip install" in head and re.search(r"isn't in the package|not in the package", head), \
        f"{rel}: say before the first command that a pip install isn't enough, and why"
    assert "Windows" in text and "PowerShell" in text
    assert "OneDrive" in text and re.search(r"sleep", text, re.I)


def test_a_page_without_the_checkout_fails():
    assert before_first_command("Run it:\n\n    python3 -m validation run x\n") is not None
    assert not CHECKOUT.search(before_first_command("Run it:\n\n    python3 -m validation run x\n"))
    assert CHECKOUT.search(before_first_command("From a clone:\n\n    py -m validation\n"))
