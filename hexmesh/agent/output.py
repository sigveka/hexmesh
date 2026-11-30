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
"""Output for people (decision 0061), shared by the ``hexmesh`` command and
a checkout's ``python3 -m validation``.

What a command prints for people is Markdown: headings, pipe tables with
aligned columns, ``code`` spans and lists.  It reads in a terminal and
pastes into an editor, an issue or an email as it is; ``> out.md`` gives
a clean file.  Colour and bold are added only when the stream is a
terminal and ``NO_COLOR`` is unset.  Progress goes to stderr.  Every
command ends with a **Next:** block.  ``--json`` (or
``HEXMESH_OUTPUT=json``) gives the agents' envelope instead::

    doc = Doc()
    doc.h("Cells", 2)
    doc.table(["fitting", "cells"], [["0 Straight", 1200]], align="lr")
    doc.next([("hexmesh build example --out mesh.msh", "mesh it")])
    write(doc.render(color=use_color()))
"""

from __future__ import annotations

import os
import re
import sys
from typing import Any

_BOLD, _CYAN, _RED, _GREEN, _RESET = "\033[1m", "\033[36m", "\033[31m", "\033[32m", "\033[0m"


def code(text) -> str:
    """*text* as a Markdown code span (backticks inside get a longer fence)."""
    text = str(text)
    fence = "``" if "`" in text else "`"
    pad = " " if fence == "``" else ""
    return f"{fence}{pad}{text}{pad}{fence}"


def json_mode(flag: bool = False) -> bool:
    """The envelope instead of Markdown: ``--json``, or ``HEXMESH_OUTPUT=json``."""
    return flag or os.environ.get("HEXMESH_OUTPUT", "").strip().lower() == "json"


def use_color(stream=None) -> bool:
    """Colour only on a terminal, and never with ``NO_COLOR`` or ``TERM=dumb``."""
    stream = sys.stdout if stream is None else stream
    if os.environ.get("NO_COLOR") or os.environ.get("TERM") == "dumb":
        return False
    isatty = getattr(stream, "isatty", None)
    return bool(isatty and isatty())


def progress(message: str) -> None:
    """A progress line, on stderr: stdout stays the result."""
    print(message, file=sys.stderr, flush=True)


def write(text: str, stream=None) -> None:
    """*text* to *stream* (stdout) as UTF-8 with ``\\n`` line endings."""
    stream = sys.stdout if stream is None else stream
    buf = getattr(stream, "buffer", None)
    if buf is not None:
        buf.write(text.encode("utf-8"))
    else:
        stream.write(text)
    stream.flush()


def _cell(value) -> str:
    if value is None:
        return "—"
    if isinstance(value, float):
        return f"{value:.4g}"
    if isinstance(value, int) and not isinstance(value, bool):
        return f"{value:,}".replace(",", " ")
    return str(value).replace("|", "\\|").replace("\n", " ")


class Doc:
    """A Markdown document, built block by block and rendered once."""

    def __init__(self):
        # (kind, body): the body's shape depends on the kind (render reads it), so Any
        self._blocks: list[tuple[str, Any]] = []

    def h(self, text: str, level: int = 2) -> "Doc":
        self._blocks.append(("h", (level, text)))
        return self

    def p(self, text: str) -> "Doc":
        self._blocks.append(("p", text))
        return self

    def bullets(self, items) -> "Doc":
        items = [str(i) for i in items]
        if items:
            self._blocks.append(("ul", items))
        return self

    def table(self, headers, rows, align: str | None = None) -> "Doc":
        """A pipe table; *align* one letter per column, ``l`` or ``r``
        (default: ``r`` where every value is a number)."""
        rows = [list(r) for r in rows]
        if align is None:
            align = "".join(
                "r" if rows and all(isinstance(r[i], (int, float)) and not isinstance(r[i], bool)
                                    for r in rows if r[i] is not None) else "l"
                for i in range(len(headers)))
        self._blocks.append(("table", (list(headers), rows, align)))
        return self

    def code_block(self, text: str, lang: str = "") -> "Doc":
        self._blocks.append(("pre", (lang, text.rstrip("\n"))))
        return self

    def next(self, steps) -> "Doc":
        """The **Next:** block: one to three ``(command, what it does)``."""
        steps = [s for s in steps if s]
        if steps:
            self._blocks.append(("next", steps))
        return self

    def render(self, color: bool = False) -> str:
        def bold(s):
            return f"{_BOLD}{s}{_RESET}" if color else s

        def spans(s):
            if not color:
                return s
            return re.sub(r"`[^`]+`", lambda m: f"{_CYAN}{m.group(0)}{_RESET}", s)

        out = []
        for kind, body in self._blocks:
            if kind == "h":
                level, text = body
                out.append(bold(f"{'#' * level} {text}"))
            elif kind == "p":
                out.append(spans(body))
            elif kind == "ul":
                out.append("\n".join(f"- {spans(i)}" for i in body))
            elif kind == "pre":
                lang, text = body
                out.append(f"```{lang}\n{text}\n```")
            elif kind == "table":
                headers, rows, align = body
                cells = [[_cell(c) for c in r] for r in rows]
                width = [max([len(h)] + [len(r[i]) for r in cells] + [3])
                         for i, h in enumerate(headers)]

                def line(vals):
                    return "| " + " | ".join(
                        (v.rjust(w) if a == "r" else v.ljust(w))
                        for v, w, a in zip(vals, width, align)) + " |"
                rule = "|" + "|".join(("-" * (w + 1) + ":") if a == "r" else ("-" * (w + 2))
                                      for w, a in zip(width, align)) + "|"
                out.append("\n".join([bold(line(headers)), rule]
                                     + [spans(line(r)) for r in cells]))
            elif kind == "next":
                lines = [bold("**Next:**")]
                for step in body:
                    cmd, why = step if isinstance(step, tuple) else (step, "")
                    lines.append(f"- {spans(code(cmd))}" + (f": {why}" if why else ""))
                out.append("\n".join(lines))
        return "\n\n".join(out) + "\n"


def status_mark(ok: bool | None, color: bool = False) -> str:
    """``ok``, ``FAIL`` or ``—``: words, so a pasted table keeps its meaning."""
    if ok is None:
        return "—"
    word = "ok" if ok else "FAIL"
    if not color:
        return word
    return f"{_GREEN if ok else _RED}{word}{_RESET}"
