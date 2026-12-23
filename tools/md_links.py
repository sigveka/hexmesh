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
Relative links in Markdown files (task 0256): every link, image and
``<a href>`` target that isn't a URL resolves to a file, and a
``#anchor`` into a ``.md`` file to one of its headings (GitHub's ids) or
an explicit ``<a id>``.  Links inside code are left out.  A link target
with an elision (``…``), URL or not, is an error: it was shortened for
reading and leads nowhere.

``tests/project/test_readme.py`` checks the user pages with it;
``tools/local_check.py --before-push`` checks the records and pages a
push changes.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

ELLIPSIS = "…"


def strip_code(text: str) -> str:
    """*text* without fenced blocks and inline code; inline code may wrap
    to the next line, never past a blank one."""
    text = re.sub(r"^```.*?^```", "", text, flags=re.M | re.S)
    return re.sub(r"`(?:[^`\n]|\n(?![ \t]*\n))*`", "", text)


def slugs(path: Path) -> set[str]:
    """GitHub's anchors for *path*'s headings, and explicit ids."""
    text = re.sub(r"^```.*?^```", "", path.read_text(encoding="utf-8"), flags=re.M | re.S)
    out, seen = set(), Counter()
    for h in re.findall(r"^#{1,6} +(.+?) *#*$", text, re.M):
        s = re.sub(r"[^\w\- ]", "", h.lower().replace("`", "")).replace(" ", "-")
        out.add(s if not seen[s] else f"{s}-{seen[s]}")
        seen[s] += 1
    out |= set(re.findall(r'<a (?:id|name)="([^"]+)"', text))
    return out


def targets(path: Path) -> list[str]:
    """Every link target in *path*, URLs included, outside code."""
    text = strip_code(path.read_text(encoding="utf-8"))
    found = re.findall(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", text)
    found += re.findall(r'<img[^>]*\bsrc="([^"]+)"', text)
    found += re.findall(r'<source[^>]*\bsrcset="([^"\s]+)', text)
    found += re.findall(r'<a[^>]*\bhref="([^"]+)"', text)
    return found


def links(path: Path) -> list[str]:
    """The relative targets: not ``http:``, ``mailto:`` or another scheme."""
    return [u for u in targets(path) if not re.match(r"^[a-z]+:", u)]


def broken(path: Path, root: Path | None = None) -> list[str]:
    """What's wrong with *path*'s links: a missing file, a missing heading,
    an elided target.  Places inside *root* are named relative to it."""
    bad = [f"{u}: elided ({ELLIPSIS}), so it leads nowhere" for u in targets(path)
           if ELLIPSIS in u]
    for link in links(path):
        if ELLIPSIS in link:
            continue
        target, _, anchor = link.partition("#")
        dest = path if not target else (path.parent / target).resolve()
        if not dest.exists():
            bad.append(f"{link}: no such file")
        elif anchor and dest.suffix == ".md" and anchor not in slugs(dest):
            where = dest.relative_to(root) if root and dest.is_relative_to(root) else dest.name
            bad.append(f"{link}: no heading #{anchor} in {where}")
    return bad
