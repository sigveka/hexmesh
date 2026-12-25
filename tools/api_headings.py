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

An entry's parameter table (decision 0072 point 2), under a line
``**Parameters**``, has the columns Name, Type, Default and Meaning; the
tool writes Type and Default from the signature (a parameter without a
default: "required"), keeps Meaning, and ``--check`` fails when the
table's names differ from the signature's.

The pages are ``API.md`` and ``docs/api/*.md`` (decision 0072 point 3).
``API.md``'s index, between ``<!-- api-index:start -->`` and
``<!-- api-index:end -->``, is generated too: every public name of
``docs/api-1.0.json``, with the first sentence of its docstring (a
constant: its value) and a link to the section that documents it (an
entry headed by the name, else a heading that names it in code, else
the section that mentions it most).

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
API_PAGES = ROOT / "docs" / "api"
INVENTORY = ROOT / "docs" / "api-1.0.json"
INDEX_START, INDEX_END = "<!-- api-index:start -->", "<!-- api-index:end -->"


def pages() -> list[Path]:
    """API.md and the pages by area."""
    return [API, *sorted(API_PAGES.glob("*.md"))]

#: where a heading's first dotted part is looked up, in order
SEARCH = ("hexmesh", "hexmesh.interchange", "hexmesh.interchange.importers",
          "hexmesh.study", "hexmesh.agent", "hexmesh.io", "hexmesh.core.shape")
#: a heading prefix that names a module
MODULES = {"pcf": "hexmesh.interchange.importers.pcf",
           "bathymetry": "hexmesh.interchange.importers.bathymetry",
           "centrelines": "hexmesh.interchange.importers.centrelines",   # not promised (task 0267)
           "irregular": "hexmesh.assembly.irregular",                    # not promised (task 0269)
           "agent": "hexmesh.agent"}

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
            # a heading names a class or function, never a submodule
            if hasattr(m, first) and not inspect.ismodule(getattr(m, first)):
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
    # a bare "*" never stands on a line of its own, where it reads as a stray
    # mark (task 0233): first, it opens the call; later, it ends the line before
    head, lines = f"{name}(", []
    for p in parts:
        if p == "*" and not lines:
            head += "*,"
        elif p == "*":
            lines[-1] += " *,"
        else:
            lines.append(f"    {p},")
    return ["```python", head, *lines, f"){ret}", "```"]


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
        [m.group("arg") for m in map(_PARAM.match, (re.sub(r",\s*\*,$", ",", b)
                                                     for b in body[1:-1])) if m]
    for a in args:
        m = re.match(r"^\**(\w+)(?:\s*:[^=]*)?\s*=\s*(.+)$", a)
        if m:
            out[m.group(1)] = m.group(2).strip()
    return out


PARAMS_LABEL = "**Parameters**"
PARAMS_HEAD = "| Name | Type | Default | Meaning |"


def _cells(row: str) -> list[str]:
    """A Markdown table row's cells (``\\|`` kept inside a cell)."""
    parts = re.split(r"(?<!\\)\|", row.strip())
    return [c.strip() for c in parts[1:-1]]


def param_rows(obj: object, written: dict[str, str]) -> dict[str, tuple[str, str]]:
    """name -> (type, default) cells for *obj*'s parameters, in order."""
    out = {}
    for p in inspect.signature(obj).parameters.values():  # type: ignore[arg-type]
        if p.name in ("self", "cls") or p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD):
            continue
        typ = f"`{_ann(p.annotation)}`".replace("|", "\\|") if p.annotation is not p.empty else ""
        if p.default is p.empty:
            default = "required"
        else:
            d = written.get(p.name)
            default = f"`{d if d is not None and _same(d, p.default) else _default(p.default)}`"
        out[p.name] = (typ, default)
    return out


#: a line naming a group of parameters, between tables (task 0246): ``*Every tee*``
GROUP = re.compile(r"\*[^*\s][^*]*\*")


def params_table(lines: list[str], first: int, end: int, name: str, obj: object,
                 written: dict[str, str], changed: list[str]) -> None:
    """Rewrite the Type and Default cells of the entry's parameter table in
    lines[first:end] in place; note a row set that differs from the
    signature in *changed*.

    The parameters may be split by use into several tables, each after a
    line naming its group in italics (``*Duct taps*``); together they list
    the signature's parameters once each, in its order (task 0246).  A
    Default cell that starts "required" stays as written where the code's
    default is ``None``: the code checks it later."""
    try:
        at = next(k for k in range(first, end) if lines[k].strip() == PARAMS_LABEL)
    except StopIteration:
        return
    want = param_rows(obj, written)
    seen: list[str] = []
    k, tables = at + 1, 0
    while k < end:
        line = lines[k].strip()
        if not line or GROUP.fullmatch(line):
            k += 1
            continue
        if not line.startswith("|"):
            break
        if line != PARAMS_HEAD:
            changed.append(f"line {k + 1}: {name}: the parameter table must start {PARAMS_HEAD}")
            return
        tables += 1
        k += 2
        while k < end and lines[k].startswith("|"):
            cells = _cells(lines[k])
            m = re.fullmatch(r"`(\w+)`", cells[0]) if cells else None
            if m and m.group(1) in want:
                typ, default = want[m.group(1)]
                if default == "`None`" and len(cells) > 2 and cells[2].startswith("required"):
                    default = cells[2]
                new = (f"| `{m.group(1)}` | {typ} | {default} "
                       f"| {cells[3] if len(cells) > 3 else ''} |")
                if new != lines[k]:
                    changed.append(f"line {k + 1}: {name}: the row of {m.group(1)}")
                    lines[k] = new
                seen.append(m.group(1))
            else:
                changed.append(f"line {k + 1}: {name}: a row for no parameter: {lines[k][:60]}")
            k += 1
    if not tables:
        changed.append(f"line {at + 1}: {name}: the parameter table must start {PARAMS_HEAD}")
        return
    if seen != list(want):
        changed.append(f"line {at + 1}: {name}: the table's parameters {seen} aren't the "
                       f"signature's {list(want)}")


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
        written = _block_defaults(lines[a:b])
        new = render(name, obj, written)
        if new != lines[a:b]:
            changed.append(f"line {a + 1}: {name}:\n  - " + "\n  - ".join(lines[a:b])
                           + "\n  + " + "\n  + ".join(new))
            lines[a:b] = new
        first, end = _section(lines, i)
        params_table(lines, first, end, name, obj, written, changed)
        a, b = _block(lines, first, end, name) or (first, first)
        prose = "\n".join(lines[first:a] + lines[b:end])
        for p in inspect.signature(obj).parameters:          # type: ignore[arg-type]
            if p not in ("self", "cls", "args", "kwargs", "kw", "options") \
                    and not re.search(rf"\b{re.escape(p)}\b", prose):
                unmentioned.append(f"{name}: {p}")
        i = end
    return "\n".join(lines), changed, unmentioned


def _first_sentence(doc: str) -> str:
    """A docstring's first sentence, as one Markdown table cell."""
    para = " ".join(doc.strip().split("\n\n")[0].split())
    para = re.sub(r":(?:func|class|meth|data|attr|mod|exc):`~?([^`]+)`", r"``\1``", para)
    m = re.match(r"^(.+?\.)(?:\s|$)", para)
    one = (m.group(1) if m else para).rstrip(":.")
    return one.replace("|", "\\|")


#: a parenthetical that cites the project's records, or says nothing to a
#: reader: "(task 0106)", "(decision 0008, decision 0053)", "(rule A4)",
#: "(module docstring)".  The index's summaries leave it out (task 0246).
_PROCESS = re.compile(r"\s*\((?:[^()]*?\b(?:tasks?|decisions?|rule)\s+[A-Z]?\d+[^()]*"
                      r"|module docstring)\)")


def _plain(text: str, params: set[str] = frozenset()) -> str:
    """A summary as Markdown, without process numbers: ``x`` → `x`; *arg*
    → `arg` for a parameter, plain for emphasis (task 0246)."""
    text = _PROCESS.sub("", text)
    text = re.sub(r"``([^`]+)``", r"`\1`", text)
    text = re.sub(r"(?<![*\w])\*([^*\s][^*]*?)\*(?![*\w])",
                  lambda m: f"`{m.group(1)}`" if m.group(1) in params else m.group(1), text)
    return text.strip()


def _comment_of(name: str) -> str | None:
    """The ``#:`` comment above *name*'s definition in hexmesh's source:
    what a mapping maps."""
    for f in sorted((ROOT / "hexmesh").rglob("*.py")):
        lines = f.read_text(encoding="utf-8").split("\n")
        for i, line in enumerate(lines):
            if re.match(rf"{re.escape(name)}\s*[:=]", line):
                k, doc = i - 1, []
                while k >= 0 and lines[k].startswith("#:"):
                    doc.insert(0, lines[k][2:].strip())
                    k -= 1
                if doc:
                    return " ".join(doc)
    return None


def summary(module: str, name: str, entry: dict) -> str:
    """One line for *name*: its own docstring's first sentence (not one it
    inherits); for a value, what the inventory records of it, and for a
    mapping the comment above it.  In Markdown, without process numbers
    (task 0246)."""
    kind = entry.get("kind")
    if kind == "constant":
        return f"constant: `{entry['value']:.6g}`" if isinstance(entry.get("value"), float) \
            else f"constant: `{entry.get('value')!r}`"
    if kind == "type_alias":
        return "type alias"
    if kind == "mapping":
        said = _comment_of(name)
        n = len(entry.get("keys", []))
        return (_plain(_first_sentence(said)) + f" ({n} key{'' if n == 1 else 's'})") if said \
            else f"mapping, {n} keys"
    if kind == "tuple":
        items = [str(i.get("value", i.get("class", "").split(".")[-1])) for i in entry["items"]]
        return "tuple: " + ", ".join(f"`{i}`" for i in items)
    obj = getattr(importlib.import_module(module), name)
    own = vars(obj).get("__doc__") if inspect.isclass(obj) else getattr(obj, "__doc__", None)
    # a dataclass without a docstring gets one made from its signature: a
    # str on Python 3.11, a lazy object on 3.15 (task 0231).  Neither says
    # what the class is.
    if not isinstance(own, str) or own.startswith(f"{obj.__name__}("):
        own = None
    try:
        params = set(inspect.signature(obj).parameters)
    except (TypeError, ValueError):
        params = set()
    return _plain(_first_sentence(inspect.cleandoc(own)), params) if own else "—"


def _sections(path: Path) -> list[tuple[str, str, str]]:
    """(heading text, anchor, body) of each ## to #### section of *path*."""
    out, head, body = [], None, []
    for line in path.read_text(encoding="utf-8").split("\n"):
        m = re.match(r"^#{2,4} (.*)", line)
        if m:
            if head is not None:
                out.append((head, slug(head), "\n".join(body)))
            head, body = m.group(1), []
        elif head is not None:
            body.append(line)
    if head is not None:
        out.append((head, slug(head), "\n".join(body)))
    return out


def locate(name: str, by_page: dict[str, list], home: str = "") -> str:
    """The link target of *name*: ``docs/api/<page>.md#<anchor>``; among
    sections that only mention it, those of its module's page *home*
    first."""
    # an entry: its heading is the name, or a dotted name ending in it
    # (``Assembly.add``, ``agent.advise``, ``pcf.read_pcf``)
    exact = re.compile(rf"`?(?:[A-Za-z_]\w*\.)*{re.escape(name)}`?")
    for page, secs in by_page.items():
        for head, anchor, _ in secs:
            if exact.fullmatch(head):
                return f"{page}#{anchor}"
    for page, secs in by_page.items():
        for head, anchor, _ in secs:
            if re.search(rf"`[\w.]*\b{re.escape(name)}\b[^`]*`", head):
                return f"{page}#{anchor}"
    pat = re.compile(rf"`[\w.]*\b{re.escape(name)}\b|\b{re.escape(name)}\(")
    for pool in ({home: by_page[home]} if home in by_page else {}, by_page):
        best, count = "", 0
        for page, secs in pool.items():
            for _head, anchor, body in secs:
                n = len(pat.findall(body))
                if n > count:
                    best, count = f"{page}#{anchor}", n
        if best:
            return best
    return ""


#: a module's page, for a name no section mentions
MODULE_PAGES = {"hexmesh": "network", "hexmesh.assembly": "network", "hexmesh.core": "cross-sections",
                "hexmesh.errors": "errors", "hexmesh.interchange": "interchange",
                "hexmesh.interchange.importers": "interchange", "hexmesh.io": "meshing",
                "hexmesh.study": "study-runner", "hexmesh.study.openfoam": "study-runner",
                "hexmesh.agent": "agent", "hexmesh.types": "network", "hexmesh.units": "network"}


def index() -> str:
    """The index table, every public name once (its modules listed)."""
    inv = json.loads(INVENTORY.read_text(encoding="utf-8"))["python"]
    by_page = {f"docs/api/{p.name}": _sections(p) for p in sorted(API_PAGES.glob("*.md"))}
    names: dict[str, list[str]] = {}
    for module, entries in inv.items():
        for name in entries:
            names.setdefault(name, []).append(module)
    rows = ["| Name | Module | What it is | Page |", "|---|---|---|---|"]
    for name in sorted(names, key=lambda n: (n.lower(), n)):
        mods = names[name]
        home = f"docs/api/{MODULE_PAGES[mods[0]]}.md"
        where = locate(name, by_page, home) or home
        page = where.split("/")[-1].split(".")[0]
        link = f"[{page}]({where})"
        rows.append(f"| `{name}` | {', '.join(f'`{m}`' for m in mods)} "
                    f"| {summary(mods[0], name, inv[mods[0]][name])} | {link} |")
    return "\n".join(rows)


def with_index(text: str) -> str:
    """*text* (API.md) with its index regenerated."""
    a, b = text.index(INDEX_START), text.index(INDEX_END)
    return text[:a + len(INDEX_START)] + "\n" + index() + "\n" + text[b:]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--check", action="store_true",
                    help="compare only; exit 1 when a signature block or the index differs")
    args = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):          # Windows' console code page can't print "…"
        sys.stdout.reconfigure(encoding="utf-8")
    differ, rewrote = [], 0
    # API.md last: its index reads the pages as rewritten
    for path in sorted(pages(), key=lambda p: p == API):
        text = path.read_text(encoding="utf-8")
        new, changed, unmentioned = headings(text)
        if path == API:
            new = with_index(new)
            if new != headings(text)[0]:
                changed.append("the index")
        rel = path.relative_to(ROOT).as_posix()
        if unmentioned:
            print(f"{rel}: parameters their section's prose doesn't mention (not a failure):")
            print("\n".join(f"  {u}" for u in unmentioned))
        if changed:
            differ += [f"{rel}: {c}" for c in changed]
            if not args.check:
                path.write_text(new, encoding="utf-8", newline="\n")
                rewrote += len(changed)
    if args.check:
        if differ:
            print(f"{len(differ)} signature blocks or index rows differ from the code; run "
                  "python3 tools/api_headings.py\n" + "\n".join(differ))
            return 1
        print("the API pages' signature blocks and API.md's index match the code")
        return 0
    print(f"rewrote {rewrote} blocks or indexes" if rewrote else "nothing to rewrite")
    return 0


if __name__ == "__main__":
    sys.exit(main())
