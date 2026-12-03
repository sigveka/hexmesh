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
API.md's signature headings, generated from the code (decision 0064,
task 0214).  From the repository root::

    python3 tools/api_headings.py            # rewrite the headings in API.md
    python3 tools/api_headings.py --check    # compare, exit 1 on a difference

A signature heading is a level-3 heading that is one code span with a
call in it: ``### `Bend(radius, angle, …)` ``.  The tool resolves the
name before the parenthesis (``Bend``, ``Assembly.to_mesh``,
``pcf.read_pcf``) and writes its signature from ``inspect.signature``:
every parameter with its annotation as written, its default, and the
return annotation (not for a class).  A default keeps the heading's own
text when that text evaluates to the same value (``0.11 * inch``), so a
readable default stays readable.  The prose under each heading stays
hand-written.

``--check`` also lists, without failing, each parameter that its
section's prose never mentions.

``tests/project/test_api_headings.py`` runs ``--check``.
"""

from __future__ import annotations

import argparse
import importlib
import inspect
import json
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
API = ROOT / "API.md"

#: where a heading's first dotted part is looked up, in order
SEARCH = ("hexmesh", "hexmesh.interchange", "hexmesh.interchange.importers",
          "hexmesh.study", "hexmesh.agent", "hexmesh.io")
#: a heading prefix that names a module
MODULES = {"pcf": "hexmesh.interchange.importers.pcf",
           "bathymetry": "hexmesh.interchange.importers.bathymetry"}

HEADING = re.compile(r"^### `(?P<name>[A-Za-z_][\w.]*)\((?P<args>.*)\)(?P<ret>(?: -> [^`]*)?)`$")


def resolve(name: str) -> object:
    """The object a heading names: ``Bend``, ``Assembly.to_mesh``,
    ``pcf.read_pcf``."""
    first, *rest = name.split(".")
    if first in MODULES:
        obj: object = importlib.import_module(MODULES[first])
    else:
        for mod in SEARCH:
            m = importlib.import_module(mod)
            if hasattr(m, first):
                obj = getattr(m, first)
                break
        else:
            raise LookupError(f"{name}: {first!r} is in none of {', '.join(SEARCH)}")
    for part in rest:
        obj = getattr(obj, part)
    return obj


def _split_args(text: str) -> list[str]:
    """*text* split at its top-level commas."""
    out, depth, quote, cur = [], 0, "", ""
    for ch in text:
        if quote:
            cur += ch
            if ch == quote:
                quote = ""
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "([{":
            depth += 1
        elif ch in ")]}":
            depth -= 1
        elif ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
            continue
        cur += ch
    if cur.strip():
        out.append(cur.strip())
    return out


def _written_defaults(args: str) -> dict[str, str]:
    """name -> the default as the heading writes it."""
    out = {}
    for a in _split_args(args):
        m = re.match(r"^\**(\w+)(?:\s*:[^=]*)?\s*=\s*(.+)$", a)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def _same(text: str, value: object) -> bool:
    """Whether *text* evaluates to *value* (units in scope)."""
    from hexmesh import units
    try:
        got = eval(text, {"__builtins__": {}}, vars(units))   # noqa: S307  (our own docs)
    except Exception:
        return False
    if isinstance(value, float) and isinstance(got, (int, float)):
        return math.isclose(got, value, rel_tol=1e-12, abs_tol=0.0)
    return bool(got == value) and type(got) is type(value)


def _default(value: object) -> str:
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    return repr(value)


def _ann(a: object) -> str:
    """An annotation as written, without the quotes of a forward reference."""
    text = a if isinstance(a, str) else inspect.formatannotation(a)
    return text[1:-1] if len(text) > 1 and text[0] == text[-1] and text[0] in "'\"" else text


def render(name: str, obj: object, written: dict[str, str]) -> str:
    """The heading for *obj*, keeping *written* defaults that still hold."""
    sig = inspect.signature(obj)       # type: ignore[arg-type]  # resolve() gives callables
    parts: list[str] = []
    star = slash = False
    for p in sig.parameters.values():
        if p.name in ("self", "cls"):
            continue
        if p.kind is p.KEYWORD_ONLY and not star:
            parts.append("*")
            star = True
        if p.kind is p.VAR_POSITIONAL:
            star = True
        if slash and p.kind is not p.POSITIONAL_ONLY:
            parts.append("/")
            slash = False
        text = {p.VAR_POSITIONAL: "*", p.VAR_KEYWORD: "**"}.get(p.kind, "") + p.name
        ann = p.annotation is not p.empty
        if ann:
            text += f": {_ann(p.annotation)}"
        if p.default is not p.empty:
            d = written.get(p.name)
            d = d if d is not None and _same(d, p.default) else _default(p.default)
            text += f" = {d}" if ann else f"={d}"
        parts.append(text)
        slash = p.kind is p.POSITIONAL_ONLY
    if slash:
        parts.append("/")
    ret = ""
    if not inspect.isclass(obj) and sig.return_annotation is not sig.empty:
        r = _ann(sig.return_annotation)
        if r != "None":
            ret = f" -> {r}"
    return f"### `{name}({', '.join(parts)}){ret}`"


def _section(lines: list[str], i: int) -> str:
    """The prose under heading line *i*, up to the next heading of level 1–3."""
    out = []
    for line in lines[i + 1:]:
        if re.match(r"^#{1,3} ", line):
            break
        out.append(line)
    return "\n".join(out)


def headings(text: str) -> tuple[str, list[str], list[str]]:
    """API.md with its headings regenerated; the headings that changed
    (old -> new); the parameters no section mentions."""
    lines = text.split("\n")
    changed, unmentioned = [], []
    for i, line in enumerate(lines):
        m = HEADING.match(line)
        if not m:
            continue
        name = m.group("name")
        try:
            obj = resolve(name)
        except (LookupError, AttributeError) as e:
            changed.append(f"line {i + 1}: can't resolve {name}: {e}")
            continue
        new = render(name, obj, _written_defaults(m.group("args")))
        if new != line:
            changed.append(f"line {i + 1}:\n  - {line}\n  + {new}")
            lines[i] = new
        prose = _section(lines, i)
        for p in inspect.signature(obj).parameters:          # type: ignore[arg-type]
            if p not in ("self", "cls", "args", "kwargs", "kw", "options") \
                    and not re.search(rf"\b{re.escape(p)}\b", prose):
                unmentioned.append(f"{name}: {p}")
    return "\n".join(lines), changed, unmentioned


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true",
                    help="compare only; exit 1 when a heading differs from the code")
    args = ap.parse_args(argv)
    text = API.read_text(encoding="utf-8")
    new, changed, unmentioned = headings(text)
    if unmentioned:
        print("parameters their section's prose doesn't mention (not a failure):")
        print("\n".join(f"  {u}" for u in unmentioned))
    if args.check:
        if changed:
            print(f"{len(changed)} API.md headings differ from the code; run "
                  "python3 tools/api_headings.py\n" + "\n".join(changed))
            return 1
        print("API.md's signature headings match the code")
        return 0
    if new != text:
        API.write_text(new, encoding="utf-8", newline="\n")
    print(f"rewrote {len(changed)} headings" if changed else "nothing to rewrite")
    return 0


if __name__ == "__main__":
    sys.exit(main())
