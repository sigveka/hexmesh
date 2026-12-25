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
The study file (decision 0025, task 0042).

A study file is JSON::

    {
      "template":   {"python": "module:function"}      # build(params) -> Assembly
                  | {"json": "network.json"},          # to_dict() with "$name"s
      "parameters": {"D": 0.1},                        # fixed, in every variant
      "sampling":   {"grid":  {"radius": [0.2, 0.3], "angle": [45, 90]}}
                  | {"table": {"rows": [{...}, ...]} | {"csv": "rows.csv"}}
                  | {"lhs":   {"ranges": {"radius": [0.2, 0.4]}, "n": 8, "seed": 1}},
      "budget":     {"max_cells_variant": 100000, "max_cells_total": 1000000},
      "output":     "out",                             # default "study"
      "jobs":       1,                                 # mesh processes at once
      "format":     "msh" | "openfoam",                # default "msh"
      "walls_by_fitting": false,
      "layout":     "fixed",                           # every variant on one mesh layout
      "case": {"template": "case", "split_regions": false},
      "run":  {"command": "./Allrun", "cores_per_job": 1,
               "post": "module:function", "timeout": 3600, "warm_start": false}
    }

Every key but ``template`` is optional; paths are relative to the study
file.  A variant's parameters are ``parameters`` updated by one sample.

**Python template**: ``module:function`` is imported with the study
file's directory first on ``sys.path``, and called with the variant's
parameters as one dict; it returns an ``Assembly``.

**JSON template**: an ``Assembly.to_dict()`` description in which any
value may be the string ``"$name"``: the whole value is replaced by the
parameter ``name``.  There are no expressions; ``"$$x"`` is the literal
string ``"$x"``.  A placeholder without a parameter, or a parameter no
placeholder uses, is an error.

**case** (task 0043; needs ``"format": "openfoam"``): ``template`` is an
OpenFOAM case directory without a mesh.  Each meshed variant gets a copy
in ``variants/<hash>/case``: the mesh converted (``gmshToFoam``, with
``-keepOrientation`` when the mesh's worst scaled Jacobian is positive,
task 0108; and ``splitMeshRegions -cellZonesOnly`` with ``split_regions``), its patches
retyped from the role manifest, and ``$name`` tokens in its dictionaries
replaced by the variant's parameters
(``hexmesh.study.openfoam.substitute_case``).

**layout** (task 0266, decision 0084): ``"fixed"`` requires every
variant to have the first variant's topology key, so their meshes share
one layout, cell for cell.  Preflight checks it before meshing and names
the parameters that differ.  Not promised for 1.0.

**run**: ``command`` runs in each case directory (with the OpenFOAM
environment), at most ``jobs`` at once, and ``jobs × cores_per_job``
must not exceed the machine's cores.  Then ``post`` (``module:function``,
imported like a Python template) is called as ``post(case_path,
params)`` and returns a dict: the variant's result.  With
``warm_start`` (task 0266), the variants of each topology key run one
after another in the study's order, and each starts from the last
finished one's latest fields (``hexmesh.study.openfoam.warm_start``).
Not promised for 1.0.
"""

from __future__ import annotations

import hashlib
import importlib
import json
import math
import os
import re
import sys
from collections.abc import Callable
from dataclasses import KW_ONLY, dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Any

from ..errors import HexmeshError
from ..types import JSONObject, JSONValue

if TYPE_CHECKING:
    from ..assembly import Assembly

KEYS = {"template", "parameters", "sampling", "budget", "output", "jobs", "format",
        "walls_by_fitting", "layout", "case", "run"}
CASE_KEYS = {"template", "split_regions"}
RUN_KEYS = {"command", "cores_per_job", "post", "timeout", "warm_start"}
LAYOUTS = ("fixed",)
BUDGET_KEYS = {"max_cells_variant", "max_cells_total"}
FORMATS = ("msh", "openfoam")
_PLACEHOLDER = re.compile(r"^\$([A-Za-z_]\w*)$")


class StudyError(HexmeshError):
    """A study file that can't be used, with what is wrong."""


class StudyTypeError(StudyError, TypeError):
    """A :class:`StudyError` for an argument of the wrong kind.

    It is also a ``TypeError``, so ``except TypeError`` still catches it."""


@dataclass
class Study:
    """A loaded study file, its keys as fields (``load_study``)."""

    path:       Path
    _: KW_ONLY
    template:   JSONObject
    parameters: JSONObject = field(default_factory=dict)
    sampling:   JSONObject | None = None
    budget:     JSONObject = field(default_factory=dict)
    output:     Path = Path("study")
    jobs:       int = 1
    format:     str = "msh"
    walls_by_fitting: bool = False
    case:       JSONObject | None = None
    run:        JSONObject | None = None
    raw:        JSONObject = field(default_factory=dict)

    @property
    def root(self) -> Path:
        return self.path.parent

    @property
    def mesh_name(self) -> str:
        return "mesh.msh"

    def resolve(self, p: str | os.PathLike[str]) -> Path:
        p = Path(p)
        return p if p.is_absolute() else self.root / p

    # -- templates -----------------------------------------------------------

    def function(self, target: str, what: str) -> Callable[..., Any]:
        """Import ``module:function``, the study file's directory first on
        ``sys.path``."""
        if not isinstance(target, str) or target.count(":") != 1:
            fix = (target.rsplit(".", 1) if isinstance(target, str) and ":" not in target
                   and "." in target else ["template", "build"])
            raise StudyError(f"{what} must be 'module:function', got {target!r}",
                             code="study_function_invalid", where={"field": what}, value=target,
                             hint=f"e.g. '{':'.join(fix)}'")
        mod, fn = target.split(":")
        root = str(self.root)
        if root not in sys.path:
            sys.path.insert(0, root)
        def not_found(e, hint=None):
            return StudyError(f"{what} {target!r}: {e}", code="study_function_not_found",
                              where={"field": what}, hint=hint)
        try:
            module = importlib.import_module(mod)
        except (ImportError, AttributeError) as e:     # no hint for an error inside it
            missing = isinstance(e, ModuleNotFoundError) and e.name == mod
            raise not_found(e, f"put {mod.replace('.', '/')}.py in {root}, the study "
                               "file's folder" if missing else None) from None
        try:
            return getattr(module, fn)
        except AttributeError as e:
            raise not_found(e, f"define {fn}(params) in {mod}") from None

    def builder(self) -> Callable[[JSONObject], Assembly]:
        """``params -> Assembly`` for this study's template."""
        if "python" in self.template:
            return self.function(self.template["python"], "template.python")
        from ..assembly import Assembly
        text = self.resolve(self.template["json"]).read_text(encoding="utf-8")
        network = json.loads(text)
        return lambda params: Assembly.from_dict(substitute(network, params))

    def check_placeholders(self, names: set[str]) -> None:
        """For a JSON template: every placeholder has a parameter and every
        parameter has a placeholder."""
        if "json" not in self.template:
            return
        used = placeholders(json.loads(self.resolve(self.template["json"]).read_text(encoding="utf-8")))
        unknown, unused = sorted(used - names), sorted(names - used)
        if unknown or unused:
            raise StudyError("; ".join(
                ([f"unknown placeholder(s): {', '.join('$' + u for u in unknown)}"]
                 if unknown else [])
                + ([f"unused parameter(s): {', '.join(unused)}"] if unused else [])),
                             code="study_placeholders_mismatch",
                             value={"unknown": sorted(unknown), "unused": sorted(unused)},
                             hint="; ".join(
                                 ([f"add {', '.join(unknown)} to parameters"] if unknown else [])
                                 + ([f"use {', '.join('$' + u for u in unused)} in the template, "
                                     "or drop it from parameters"] if unused else [])))


def _did_you_mean(unknown, known) -> str | None:
    """'rename X to Y' for each unknown key with a close known one."""
    import difflib
    pairs = [(u, difflib.get_close_matches(u, sorted(known), n=1)) for u in sorted(unknown)]
    return "; ".join(f"rename {u!r} to {m[0]!r}" for u, m in pairs if m) or None


def load_study(path: str | os.PathLike[str]) -> Study:
    """Read and check a study file; a :class:`StudyError` names what is
    wrong in it."""
    path = Path(path).resolve()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        raise StudyError(f"{path}: not JSON ({e})",
                         code="study_not_json", where={"source": {"file": str(path)}}) from None
    if not isinstance(raw, dict):
        raise StudyError(f"{path}: a study file is a JSON object",
                         code="study_not_object", where={"source": {"file": str(path)}},
                         hint='e.g. {"template": {"python": "module:function"}, '
                              '"parameters": {"angle": [30, 60]}}')
    unknown = set(raw) - KEYS
    if unknown:
        raise StudyError(f"unknown study key(s): {', '.join(sorted(unknown))}; "
                         f"known: {', '.join(sorted(KEYS))}",
                         code="study_key_unknown", value=sorted(unknown), limit=sorted(KEYS),
                         hint=_did_you_mean(unknown, KEYS))
    tpl = raw.get("template")
    if not isinstance(tpl, dict) or len(tpl) != 1 or next(iter(tpl)) not in ("python", "json"):
        raise StudyError('template must be {"python": "module:function"} or {"json": "path"}',
                         code="study_template_invalid", where={"field": "template"})
    budget = raw.get("budget", {})
    if set(budget) - BUDGET_KEYS:
        raise StudyError(f"unknown budget key(s): {', '.join(sorted(set(budget) - BUDGET_KEYS))}",
                         code="study_key_unknown", where={"field": "budget"},
                         value=sorted(set(budget) - BUDGET_KEYS), limit=sorted(BUDGET_KEYS),
                         hint=_did_you_mean(set(budget) - BUDGET_KEYS, BUDGET_KEYS))
    fmt = raw.get("format", "msh")
    if fmt not in FORMATS:
        raise StudyError(f"format must be one of {FORMATS}, got {fmt!r}",
                         code="option_invalid", where={"field": "format"}, value=fmt,
                         limit=list(FORMATS))
    jobs = raw.get("jobs", 1)
    if not isinstance(jobs, int) or jobs < 1:
        raise StudyError(f"jobs must be a positive integer, got {jobs!r}",
                         code="count_below_minimum", where={"field": "jobs"}, value=jobs,
                         limit={"min": 1, "integer": True})
    layout = raw.get("layout")
    if layout is not None and layout not in LAYOUTS:
        raise StudyError(f"layout must be one of {LAYOUTS}, got {layout!r}",
                         code="option_invalid", where={"field": "layout"}, value=layout,
                         limit=list(LAYOUTS))
    case, run = raw.get("case"), raw.get("run")
    for name, block, keys, required in (("case", case, CASE_KEYS, "template"),
                                        ("run", run, RUN_KEYS, "command")):
        if block is None:
            continue
        if not isinstance(block, dict) or required not in block:
            raise StudyError(f"{name} must be an object with {required!r}",
                             code="study_block_invalid", where={"field": name})
        if set(block) - keys:
            raise StudyError(f"unknown {name} key(s): {', '.join(sorted(set(block) - keys))}",
                             code="study_key_unknown", where={"field": name},
                             value=sorted(set(block) - keys), limit=sorted(keys),
                             hint=_did_you_mean(set(block) - keys, keys))
    if case is not None and fmt != "openfoam":
        raise StudyError('a case stage needs "format": "openfoam" (the role manifest)',
                         code="study_case_needs_openfoam", where={"field": "format"}, value=fmt)
    if run is not None and case is None:
        raise StudyError("a run stage needs a case stage",
                         code="study_run_needs_case", where={"field": "run"})
    if run is not None:
        cores = run.get("cores_per_job", 1)
        if not isinstance(cores, int) or cores < 1:
            raise StudyError(f"run.cores_per_job must be a positive integer, got {cores!r}",
                             code="count_below_minimum", where={"field": "run.cores_per_job"},
                             value=cores, limit={"min": 1, "integer": True})
        if not isinstance(run.get("warm_start", False), bool):
            raise StudyError(f"run.warm_start must be true or false, got {run['warm_start']!r}",
                             code="option_invalid", where={"field": "run.warm_start"},
                             value=run["warm_start"], limit=[True, False])
    study = Study(path=path, template=tpl, parameters=dict(raw.get("parameters", {})),
                  sampling=raw.get("sampling"), budget=budget, jobs=jobs, format=fmt,
                  walls_by_fitting=bool(raw.get("walls_by_fitting", False)),
                  case=case, run=run, raw=raw)
    study.output = study.resolve(raw.get("output", "study"))
    return study


# --- placeholders ------------------------------------------------------------

def placeholders(obj) -> set[str]:
    if isinstance(obj, dict):
        return set().union(*(placeholders(v) for v in obj.values())) if obj else set()
    if isinstance(obj, list):
        return set().union(*(placeholders(v) for v in obj)) if obj else set()
    if isinstance(obj, str):
        m = _PLACEHOLDER.match(obj)
        return {m.group(1)} if m else set()
    return set()


def substitute(obj, params: dict):
    """*obj* with every ``"$name"`` value replaced by ``params[name]``."""
    if isinstance(obj, dict):
        return {k: substitute(v, params) for k, v in obj.items()}
    if isinstance(obj, list):
        return [substitute(v, params) for v in obj]
    if isinstance(obj, str):
        if obj.startswith("$$"):
            return obj[1:]
        m = _PLACEHOLDER.match(obj)
        if m:
            if m.group(1) not in params:
                raise StudyError(f"unknown placeholder ${m.group(1)}",
                                 code="study_placeholders_mismatch", value=m.group(1),
                                 hint=f"add {m.group(1)} to parameters")
            return params[m.group(1)]
    return obj


# --- variant identity --------------------------------------------------------

def canonical(obj: object) -> JSONValue:
    """JSON-ready *obj* with floats in a canonical form: integral floats as
    ints (``90.0`` → ``90``), others by their shortest repr; NaN rejected."""
    if isinstance(obj, dict):
        return {str(k): canonical(v) for k, v in sorted(obj.items())}
    if isinstance(obj, (list, tuple)):
        return [canonical(v) for v in obj]
    if isinstance(obj, bool) or obj is None or isinstance(obj, str):
        return obj
    if isinstance(obj, int):
        return int(obj)
    if isinstance(obj, float) or hasattr(obj, "__float__"):
        f = float(obj)
        if not math.isfinite(f):
            raise StudyError(f"parameter value {obj!r} is not finite",
                             code="parameter_not_finite", value=obj)
        return int(f) if f.is_integer() and abs(f) < 2**53 else float(repr(f))
    raise StudyError(f"parameter value {obj!r} ({type(obj).__name__}) is not JSON data",
                     code="parameter_not_json", value=repr(obj))


def variant_hash(params: JSONObject, length: int = 12) -> str:
    """A short stable name for a variant's resolved parameters."""
    text = json.dumps(canonical(params), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode()).hexdigest()[:length]
