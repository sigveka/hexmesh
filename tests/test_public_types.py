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
The public API's annotations are complete and precise (decision 0064,
task 0214).  hexmesh ships ``py.typed``, so users' type checkers read
these annotations: they are part of the API.

The surface is the frozen inventory, ``docs/api-1.0.json``: each function,
and each public class's methods, properties and constructor (a
dataclass's fields are its constructor's parameters).  Every parameter
and every return is annotated, and no annotation is a bare container
(``tuple``, ``list``, ``dict``, ``set``, ``Sequence``, ``Iterable``,
``Mapping``, ``Callable``) or ``Any``.  Use the aliases in ``hexmesh.types``
(``Vec3``, ``Vec3Like``, ``JSONValue``) where they fit.

An exception goes in ``EXCEPTIONS`` with its reason.
"""

import importlib
import inspect
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# "<module>:<qualified name>.<parameter or 'return'>" -> why it stays as is
EXCEPTIONS: dict[str, str] = {
    "hexmesh.interchange.model:NetworkModel.add_port.kw":
        "forwarded to Port(...), whose fields are typed",
    "hexmesh.interchange.model:NetworkModel.add_part.kw":
        "forwarded to the part class's constructor, whose fields are typed",
    "hexmesh.interchange.model:NetworkModel.to_assembly.options":
        "forwarded to interchange.build, whose options are typed",
    "hexmesh.interchange.model:NetworkModel.to_assemblies.options":
        "forwarded to interchange.build_pieces, whose options are typed",
    "hexmesh.study.definition:Study.function.return":
        "the user's own function, imported by name: its signature is theirs",
}

_LOOSE = re.compile(r"\b(tuple|list|dict|set|frozenset|Tuple|List|Dict|Sequence|Iterable|"
                    r"Mapping|Callable)\b(?!\[)|\bAny\b")


def _annotation_text(a) -> str:
    return a if isinstance(a, str) else inspect.formatannotation(a)


def _callables():
    """(key prefix, callable, is_constructor) for every public callable."""
    inv = json.loads((ROOT / "docs/api-1.0.json").read_text(encoding="utf-8"))["python"]
    seen = set()
    for mod_name, names in inv.items():
        mod = importlib.import_module(mod_name)
        for name, entry in names.items():
            obj = getattr(mod, name)
            if entry["kind"] == "function":
                items = [(name, obj, False)]
            elif entry["kind"] == "class":
                items = []
                for member, info in entry.get("members", {}).items():
                    raw = inspect.getattr_static(obj, member)
                    if info["kind"] == "property":
                        fn = raw.fget
                    elif isinstance(raw, (classmethod, staticmethod)):
                        fn = raw.__func__
                    else:
                        fn = raw
                    items.append((f"{name}.{member}", fn, member == "__init__"))
            else:
                continue
            for qual, fn, ctor in items:
                if not getattr(fn, "__module__", "").startswith("hexmesh"):
                    continue        # made by the standard library (a Protocol's __init__)
                # a name exported from several modules is checked once
                ident = getattr(fn, "__qualname__", qual), getattr(fn, "__module__", "")
                if ident in seen:
                    continue
                seen.add(ident)
                yield f"{getattr(fn, '__module__', mod_name)}:{qual}", fn, ctor


def _problems():
    out = []
    for key, fn, ctor in _callables():
        try:
            sig = inspect.signature(fn)
        except (TypeError, ValueError):
            continue
        for p in sig.parameters.values():
            if p.name in ("self", "cls"):
                continue
            where = f"{key}.{p.name}"
            if p.annotation is inspect.Parameter.empty:
                out.append((where, "no annotation"))
            elif _LOOSE.search(_annotation_text(p.annotation)):
                out.append((where, f"loose: {_annotation_text(p.annotation)}"))
        where = f"{key}.return"
        r = sig.return_annotation
        if r is inspect.Signature.empty:
            out.append((where, "no annotation"))
        elif not ctor and _LOOSE.search(_annotation_text(r)):
            out.append((where, f"loose: {_annotation_text(r)}"))
    return [(w, why) for w, why in out if w not in EXCEPTIONS]


def test_public_signatures_are_annotated_precisely():
    problems = _problems()
    assert not problems, (
        f"{len(problems)} public annotations missing or loose (decision 0064; "
        "use hexmesh.types, or list an exception with its reason):\n"
        + "\n".join(f"  {w}: {why}" for w, why in problems))


def test_exceptions_are_still_needed():
    # an exception whose annotation got fixed is removed from the list
    raw = {w for w, _ in _problems_unfiltered()}
    stale = sorted(set(EXCEPTIONS) - raw)
    assert not stale, f"exceptions no longer needed: {stale}"


def _problems_unfiltered():
    saved = dict(EXCEPTIONS)
    EXCEPTIONS.clear()
    try:
        return _problems()
    finally:
        EXCEPTIONS.update(saved)
