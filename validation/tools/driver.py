"""The validation driver interface (task 0213, on 0198's stages).

A case's ``run.py`` is a *driver*: a module with the names
:class:`Driver` lists.  A Protocol, not a base class: drivers are modules
loaded by path (``volunteer.driver``), and a module satisfies a Protocol
as it is, with nothing to inherit and nothing to instantiate (mypy checks
a module against it).  The driver supplies only what is its own: the
levels, the six stage functions (geometry, the solver case, sampling,
the quantities) with the files each reads and writes, and the gates
(``recheck``).  Everything shared is here, once:

- :func:`stages`: the driver's stages as :mod:`stages` runs them;
- :func:`level`: a level's directory and arguments;
- :func:`run_level`: a level run and stored in ``results.json``;
- :func:`prepare`, :func:`run`, :func:`collect`: the volunteer hooks,
  as the stages (prepare is mesh and setup, run is run, collect is
  extract and evaluate; decision 0060);
- :func:`problems`: what a module lacks to be a driver.

The OpenFOAM version and Docker selection stay with the command (task
0203); a driver's solver stages receive the runner in their stamps.
"""
from __future__ import annotations

import importlib.util
import json
from pathlib import Path
from typing import Callable, Protocol

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


st = _load("stages", HERE / "stages.py")
stored = _load("stored", HERE / "results.py")

#: the stages a driver defines, in order
STAGES = st.STAGES
#: the stages that run the solver: their stamps carry the runner
SOLVER_STAGES = ("setup", "run", "extract")


class Driver(Protocol):
    """What a case's ``run.py`` defines.

    ``CASE``: its name.  ``LEVEL_ARGS``: level name → the level's arguments
    (they enter the stamps; every level's include ``level``).
    ``FILES``: stage → ``(reads, writes)``, paths in the level's
    directory (``/`` ends a directory); ``OPTIONAL``: stage → files it
    reads if there.  ``SOURCES``: stage → the files its result depends on
    (code, ``problem.json``).  ``MSH``: the mesh file the volunteer tool
    fingerprints.  Each stage is a function of a :class:`stages.Level`.
    ``recheck(data)``: the gate rows from a ``results.json``."""
    CASE: str
    LEVEL_ARGS: dict[str, dict]
    FILES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]]
    OPTIONAL: dict[str, tuple[str, ...]]
    SOURCES: dict[str, tuple[Path, ...]]
    MSH: str

    def mesh(self, level) -> object: ...
    def setup(self, level) -> object: ...
    def run(self, level) -> object: ...
    def extract(self, level) -> object: ...
    def evaluate(self, level) -> object: ...
    def plot(self, level) -> object: ...
    def recheck(self, data: dict) -> list[dict]: ...


def problems(module) -> list[str]:
    """What *module* lacks to be a :class:`Driver` (empty: it is one)."""
    out = [f"no {name}" for name in ("CASE", "LEVEL_ARGS", "FILES", "OPTIONAL", "SOURCES", "MSH",
                                     *STAGES, "recheck") if not hasattr(module, name)]
    if out:
        return out
    out += [f"FILES has no {s}" for s in STAGES if s not in module.FILES]
    out += [f"LEVEL_ARGS[{n!r}] has no 'level'" for n, a in module.LEVEL_ARGS.items()
            if a.get("level") != n]
    writes = [w for s in STAGES if s in module.FILES for w in module.FILES[s][1]]
    out += [f"{w} is written by two stages" for w in sorted(set(writes))
            if writes.count(w) > 1]
    return out


def stages(drv: Driver, runner: str = "-") -> dict:
    """*drv*'s six stages; the solver stages' stamps carry *runner*."""
    def with_runner(lv):
        return {**lv.args, "runner": runner}

    def stage(name: str):
        reads, writes = drv.FILES[name]
        return st.Stage(name, getattr(drv, name), reads=reads, writes=writes,
                        optional=drv.OPTIONAL.get(name, ()),
                        sources=drv.SOURCES.get(name, ()),
                        args=with_runner if name in SOLVER_STAGES else None)
    return {name: stage(name) for name in STAGES}


def level(drv: Driver, name: str, d: Path, n_proc: int = 1):
    """Level *name* of *drv* in directory *d*.  Raises ``ValueError`` for
    a level the driver doesn't have."""
    if name not in drv.LEVEL_ARGS:
        raise ValueError(f"{drv.CASE} has no level {name!r} (levels: {', '.join(drv.LEVEL_ARGS)})")
    return st.Level(drv.CASE, name, Path(d), drv.LEVEL_ARGS[name], n_proc)


def run_stages(drv: Driver, name: str, d: Path, *, n_proc: int = 1,
               only: tuple[str, ...] | None = None, runner: str | None = None,
               say: Callable[[str], None] = print) -> dict:
    """The stages *only* (default all) of level *name* in *d*; returns
    :func:`stages.run`'s record."""
    if runner is None:
        from hexmesh.study.openfoam import runner as current
        runner = current()
    return st.run(stages(drv, runner), level(drv, name, d, n_proc), only=only, say=say)


def values(d: Path) -> dict:
    """The level's values, as ``evaluate`` wrote them."""
    return json.loads((Path(d) / "level.json").read_text(encoding="utf-8"))


def extra(d: Path) -> dict:
    """What the level adds to ``results.json``'s ``extra``: its
    ``extra.json``, if its evaluate wrote one, else nothing."""
    path = Path(d) / "extra.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def merge_extra(store, add: dict) -> None:
    """*add* into *store*'s extras, a dict merged into the dict there by key
    (as the volunteer tool merges a contribution's)."""
    for key, val in add.items():
        have = store.data["extra"].get(key)
        store.put_extra(key, {**have, **val} if isinstance(have, dict) and isinstance(val, dict)
                        else val)


def run_level(drv: Driver, store, name: str, work: Path, keep_work: bool = False,
              n_proc: int = 1) -> dict:
    """Level *name* from *store* if stored at full precision, else every
    stage in ``work/name`` and stored (``results.run_level``: wall time,
    and the directory deleted unless *keep_work*), with its extras
    (:func:`extra`)."""
    d = Path(work) / name

    def go() -> dict:
        run_stages(drv, name, d, n_proc=n_proc)
        merge_extra(store, extra(d))
        return values(d)
    return stored.run_level(store, name, go, d, keep_work, cores=n_proc)


# --- the volunteer hooks (decision 0060: wrappers over the stages) --------------------

def prepare(drv: Driver, name: str, d: Path, mesh_only: bool = False) -> dict:
    """The mesh and setup stages, or with *mesh_only* the mesh stage.
    Returns ``{"msh": path, "check": setup.json's facts or None}``; the
    tool fingerprints the mesh and deletes it."""
    run_stages(drv, name, d, only=("mesh",) if mesh_only else ("mesh", "setup"))
    facts = Path(d) / "setup.json"
    check = None
    if not mesh_only and facts.exists():
        got = json.loads(facts.read_text(encoding="utf-8"))
        check = {k: got[k] for k in ("mesh_ok", "cells_foam", "max_non_orthogonality",
                                     "max_skewness") if k in got}
    return {"msh": Path(d) / drv.MSH, "check": check}


def run(drv: Driver, name: str, d: Path, n_proc: int) -> None:
    """The run stage on *n_proc* processes."""
    run_stages(drv, name, d, n_proc=n_proc, only=("run",))


def collect(drv: Driver, name: str, d: Path) -> dict:
    """The extract and evaluate stages: ``{"values", "extra"}``.  Refuses
    a level that isn't finished: one that hasn't converged, unless its
    values say it is ``finished`` (stopped at its step limit, say)."""
    run_stages(drv, name, d, only=("extract", "evaluate"))
    got = values(d)
    if not got.get("finished", got.get("converged", True)):
        raise ValueError(f"{name} didn't converge in "
                         f"{got.get('iterations', got.get('steps'))} iterations")
    return {"values": {**got, "steps": got.get("iterations", got.get("steps"))},
            "extra": extra(d)}
