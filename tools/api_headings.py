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
The API reference's signature blocks, generated from the code (decisions
0064 and 0072, tasks 0214 and 0231).  From the repository root::

    python3 tools/api_headings.py            # rewrite the blocks
    python3 tools/api_headings.py --check    # compare, exit 1 on a difference

An entry is a level-3 heading that is its name (``### Tee``,
``### Assembly.to_mesh``, ``### pcf.read_pcf``) with, in its section, a
``python`` block whose first line starts with the name and ``(``: its
signature.  The tool resolves the name and writes the block from
``inspect.signature``: every parameter on its own line, with its
annotation as written and its default, and the return annotation (not
for a class).  A default keeps the block's own text when that text
evaluates to the same value (``0.11 * inch``), so a readable default
stays readable.  The prose stays hand-written.

The old form, a heading that is the whole signature in one code span
(``### `Bend(radius, angle, …)` ``), is rewritten to the new one, with a
hidden anchor of the old heading's id above it, so links to it land.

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

#: the old form: the whole signature as the heading (task 0214)
OLD_HEADING = re.compile(r"^### `(?P<name>[A-Za-z_][\w.]*)\((?P<args>.*)\)(?P<ret>(?: -> [^`]*)?)`$")
#: an entry's heading: its name
HEADING = re.compile(r"^### (?P<name>[A-Za-z_][\w.]*)$")
#: a parameter line of a signature block: ``    name: ann = default,``
_PARAM = re.compile(r"^\s+(?P<arg>\**\w+(?:\s*:[^=]*)?(?:\s*=\s*.+?)?),?$")


def slug(heading: str) -> str:
    """GitHub's (and Essens's) anchor for a Markdown heading's text."""
    s = heading.strip().lower()
    s = re.sub(r"[^\w\- ]", "", s)
    return s.replace(" ", "-")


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


def render(name: str, obj: object, written: dict[str, str]) -> list[str]:
    """The signature block for *obj* (its lines, fences included), keeping
    *written* defaults that still hold: one parameter a line, or one line
    for none."""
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
    if not parts:
        return ["```python", f"{name}(){ret}", "```"]
    return ["```python", f"{name}(", *(f"    {p}," for p in parts), f"){ret}", "```"]


def _section(lines: list[str], i: int) -> tuple[int, int]:
    """The lines after heading line *i*, up to the next heading of level
    1–3: (first, end)."""
    end = i + 1
    while end < len(lines) and not re.match(r"^#{1,3} ", lines[end]):
        end += 1
    return i + 1, end


def _block(lines: list[str], first: int, end: int, name: str) -> tuple[int, int] | None:
    """The signature block of *name* in lines[first:end]: (its opening
    fence, one past its closing fence), or None."""
    for k in range(first, end - 1):
        if lines[k].strip() == "```python" and re.match(rf"^{re.escape(name)}\(", lines[k + 1]):
            close = next((m for m in range(k + 1, end) if lines[m].strip() == "```"), None)
            return None if close is None else (k, close + 1)
    return None


def _block_defaults(block: list[str]) -> dict[str, str]:
    """name -> the default as a signature block writes it."""
    out = {}
    body = block[1:-1]
    one = re.match(r"^[\w.]+\((.*)\)(?: -> .*)?$", body[0]) if len(body) == 1 else None
    args = _split_args(one.group(1)) if one else \
        [m.group("arg") for m in map(_PARAM.match, body[1:-1]) if m]
    for a in args:
        m = re.match(r"^\**(\w+)(?:\s*:[^=]*)?\s*=\s*(.+)$", a)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


def headings(text: str) -> tuple[str, list[str], list[str]]:
    """The page with its signature blocks regenerated (and old-form
    headings rewritten); what changed; the parameters no section
    mentions."""
    lines = text.split("\n")
    changed, unmentioned = [], []
    i = 0
    while i < len(lines):
        line = lines[i]
        old = OLD_HEADING.match(line)
        if old:                                   # the old form: rewrite it, anchor kept
            name = old.group("name")
            try:
                obj = resolve(name)
            except (LookupError, AttributeError) as e:
                changed.append(f"line {i + 1}: can't resolve {name}: {e}")
                i += 1
                continue
            new = [f'<a id="{slug(line[4:])}"></a>', "", f"### {name}", "",
                   *render(name, obj, _written_defaults(old.group("args")))]
            changed.append(f"line {i + 1}: {name}: the heading becomes its name and a block")
            lines[i:i + 1] = new
            i += 2                                 # now at the new heading
            line = lines[i]
        m = HEADING.match(line)
        if not m:
            i += 1
            continue
        name = m.group("name")
        first, end = _section(lines, i)
        where = _block(lines, first, end, name)
        if where is None:
            i += 1
            continue
        try:
            obj = resolve(name)
        except (LookupError, AttributeError) as e:
            changed.append(f"line {i + 1}: can't resolve {name}: {e}")
            i += 1
            continue
        a, b = where
        new = render(name, obj, _block_defaults(lines[a:b]))
        if new != lines[a:b]:
            changed.append(f"line {a + 1}: {name}:\n  - " + "\n  - ".join(lines[a:b])
                           + "\n  + " + "\n  + ".join(new))
            lines[a:b] = new
        first, end = _section(lines, i)
        a, b = _block(lines, first, end, name) or (first, first)
        prose = "\n".join(lines[first:a] + lines[b:end])
        for p in inspect.signature(obj).parameters:          # type: ignore[arg-type]
            if p not in ("self", "cls", "args", "kwargs", "kw", "options") \
                    and not re.search(rf"\b{re.escape(p)}\b", prose):
                unmentioned.append(f"{name}: {p}")
        i = end
    return "\n".join(lines), changed, unmentioned


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true",
                    help="compare only; exit 1 when a signature block differs from the code")
    args = ap.parse_args(argv)
    text = API.read_text(encoding="utf-8")
    new, changed, unmentioned = headings(text)
    if unmentioned:
        print("parameters their section's prose doesn't mention (not a failure):")
        print("\n".join(f"  {u}" for u in unmentioned))
    if args.check:
        if changed:
            print(f"{len(changed)} API.md signature blocks differ from the code; run "
                  "python3 tools/api_headings.py\n" + "\n".join(changed))
            return 1
        print("API.md's signature blocks match the code")
        return 0
    if new != text:
        API.write_text(new, encoding="utf-8", newline="\n")
    print(f"rewrote {len(changed)} signature blocks" if changed else "nothing to rewrite")
    return 0


if __name__ == "__main__":
    sys.exit(main())
