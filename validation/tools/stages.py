"""The validation stage pipeline (decision 0060 point 3, task 0198).

A case runs as six stages, each reading the files the stages before it
wrote in the level's directory, and writing its own there:

========  ===========================================  =================
stage     does                                         solver-specific
========  ===========================================  =================
mesh      hexmesh: the mesh files, ``mesh.json``       no
setup     ``problem.json`` and the mesh into a case    yes
run       the solver                                   yes
extract   raw output into ``samples/<set>.csv``        yes
evaluate  samples into the level's values              no
plot      figures                                      no
========  ===========================================  =================

The line that matters is between ``extract`` and ``evaluate``: a user of
another solver who writes the samples gets the same values and verdict.

**Stamps.**  After a stage succeeds it writes ``stamps/<stage>.json``:
the digest of its inputs, and of each output.  The inputs are the
stage's code and case files (by content), its arguments, and the files it
reads (by content; a directory by the digest its stage recorded, so a
solver's case of gigabytes is never hashed).  A stage whose stamp holds
the current digest, and whose outputs all exist, is skipped; otherwise it
runs.  A stage that reruns and writes different outputs makes the
stages reading them rerun; one that writes the same outputs (a file's
content) stops there, as their results would be the same.  A stopped stage writes no stamp, and runs again
(the run stage resumes, if its solver can).
"""
from __future__ import annotations

import csv
import hashlib
import io
import json
import time
from pathlib import Path
from typing import Callable

ROOT = Path(__file__).resolve().parents[2]
STAGES = ("mesh", "setup", "run", "extract", "evaluate", "plot")
STAMP_FORMAT = "hexmesh.validation.stamp"
SAMPLES_FORMAT = "hexmesh.validation.samples"
#: the version line every samples file starts with
SAMPLES_HEADER = f"# {SAMPLES_FORMAT} 1"


class StageError(Exception):
    """A stage can't run: its inputs are missing, or it failed."""


class Level:
    """One level of a case, run in *dir*.  *args* are the level's own
    (they enter the stamps); *n_proc* is how many processes the run stage
    may use, and doesn't (a level solved on 2 or 4 processes is the same
    level).  (Plain classes: the drivers load this file by path, where
    dataclasses can't find their module.)"""

    def __init__(self, case: str, name: str, dir: Path, args: dict | None = None,
                 n_proc: int = 1):
        self.case, self.name, self.dir = case, name, Path(dir)
        self.args, self.n_proc = dict(args or {}), n_proc


class Stage:
    """A stage: *run(level)* reads *reads* and writes *writes* (paths in
    the level's directory; a name ending in ``/`` is a directory).
    *optional*: files it reads when they are there (a solver's facts,
    which a user of another solver needn't write).  *sources*: the files
    its result depends on besides those (code, ``problem.json``), hashed
    by content.  *args(level)*: the arguments that enter its stamp
    (default: the level's)."""

    def __init__(self, name: str, run: Callable[[Level], object], *,
                 reads: tuple[str, ...] = (), writes: tuple[str, ...] = (),
                 optional: tuple[str, ...] = (), sources: tuple[Path, ...] = (),
                 args: Callable[[Level], dict] | None = None):
        self.name, self.run, self.reads, self.writes = name, run, reads, writes
        self.optional, self.sources, self.args = optional, sources, args


def code(*paths: Path) -> tuple[Path, ...]:
    """*paths* as stage sources, a directory as every ``.py`` file under
    it (``hexmesh/`` for a mesh stage: the mesh depends on all of it)."""
    out: list[Path] = []
    for p in map(Path, paths):
        out += sorted(q for q in p.rglob("*.py") if "__pycache__" not in q.parts) \
            if p.is_dir() else [p]
    return tuple(out)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def stamp_path(level: Level, stage: str) -> Path:
    return Path(level.dir) / "stamps" / f"{stage}.json"


def read_stamp(level: Level, stage: str) -> dict | None:
    path = stamp_path(level, stage)
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _producer(stages: dict[str, Stage], rel: str) -> str | None:
    return next((s.name for s in stages.values() if rel in s.writes), None)


def output_digest(stages: dict[str, Stage], level: Level, rel: str) -> str | None:
    """The digest of *rel* in the level's directory: a file's content, a
    directory's as its stage recorded it; None if it is missing."""
    path = Path(level.dir) / rel
    if rel.endswith("/"):
        if not path.is_dir():
            return None
        made = _producer(stages, rel)
        stamp = read_stamp(level, made) if made else None
        return stamp["outputs"].get(rel) if stamp else None
    if not path.is_file():
        return None
    return _sha(path.read_bytes())


def input_digest(stages: dict[str, Stage], stage: Stage, level: Level) -> str:
    """The digest of everything *stage*'s result depends on (module
    docstring).  Raises :class:`StageError` naming a missing input and the
    stage that writes it."""
    reads = {}
    for rel in stage.reads:
        got = output_digest(stages, level, rel)
        if got is None:
            made = _producer(stages, rel)
            raise StageError(f"{level.case} {level.name}: {stage.name} needs {rel}, which "
                             + (f"the {made} stage writes: run it first" if made else
                                "isn't there"))
        reads[rel] = got
    for rel in stage.optional:
        reads[rel] = output_digest(stages, level, rel)
    sources = {}
    for src in stage.sources:
        p = Path(src)
        try:
            key = p.resolve().relative_to(ROOT).as_posix()      # the same in any checkout
        except ValueError:
            key = p.name
        sources[key] = _sha(p.read_bytes())
    args = stage.args(level) if stage.args else level.args
    return _sha(json.dumps({"stage": stage.name, "sources": sources, "args": args,
                            "reads": reads}, sort_keys=True, default=str).encode("utf-8"))


def up_to_date(stages: dict[str, Stage], stage: Stage, level: Level) -> bool:
    stamp = read_stamp(level, stage.name)
    if not stamp:
        return False
    try:
        now = input_digest(stages, stage, level)
    except StageError:
        return False
    return stamp.get("inputs") == now and all(
        (Path(level.dir) / rel).exists() for rel in stage.writes)


def _write_stamp(stages: dict[str, Stage], stage: Stage, level: Level, digest: str,
                 seconds: float) -> None:
    outputs = {}
    for rel in stage.writes:
        # a directory's digest is its inputs': the same inputs make it again
        outputs[rel] = digest if rel.endswith("/") else output_digest(stages, level, rel)
    path = stamp_path(level, stage.name)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"format": STAMP_FORMAT, "version": 1, "stage": stage.name,
                                "inputs": digest, "outputs": outputs,
                                "seconds": round(seconds, 3)}, indent=1),
                    encoding="utf-8", newline="\n")


def select(names: tuple[str, ...], *, stage: str | None = None, start: str | None = None,
           stop: str | None = None) -> tuple[str, ...]:
    """The stages to consider: one (*stage*), or *start* to *stop*
    (either end open), in pipeline order."""
    for given in (stage, start, stop):
        if given is not None and given not in names:
            raise StageError(f"no stage {given!r}; the stages are {', '.join(names)}")
    if stage is not None:
        return (stage,)
    lo = names.index(start) if start else 0
    hi = names.index(stop) if stop else len(names) - 1
    if lo > hi:
        raise StageError(f"--from {start} comes after --to {stop}")
    return names[lo:hi + 1]


def run(stages: dict[str, Stage], level: Level, *, only: tuple[str, ...] | None = None,
        force: bool = False, say: Callable[[str], None] = print) -> dict[str, str]:
    """Run the stages *only* names (default: all), in order, each skipped
    when its stamp is current (unless *force*).  Returns ``{stage: "ran" |
    "skipped"}``."""
    Path(level.dir).mkdir(parents=True, exist_ok=True)
    done = {}
    for name in only or tuple(stages):
        stage = stages[name]
        if not force and up_to_date(stages, stage, level):
            say(f"[{level.name}] {name}: up to date")
            done[name] = "skipped"
            continue
        digest = input_digest(stages, stage, level)
        stamp_path(level, name).unlink(missing_ok=True)       # stale while it runs
        say(f"[{level.name}] {name}")
        t0 = time.monotonic()
        stage.run(level)
        missing = [rel for rel in stage.writes if not (Path(level.dir) / rel).exists()]
        if missing:
            raise StageError(f"{level.case} {level.name}: {name} didn't write "
                             f"{', '.join(missing)}")
        _write_stamp(stages, stage, level, digest, time.monotonic() - t0)
        done[name] = "ran"
    return done


# --- samples ---------------------------------------------------------------------

def write_samples(path: Path, columns: list[str], rows) -> None:
    """A samples file: :data:`SAMPLES_HEADER`, then CSV with *columns*
    (``repr`` of each float, so nothing is rounded)."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    out = csv.writer(buf, lineterminator="\n")
    out.writerow(columns)
    for row in rows:
        out.writerow([repr(float(v)) for v in row])
    path.write_text(SAMPLES_HEADER + "\n" + buf.getvalue(), encoding="utf-8", newline="\n")


def read_samples(path: Path, columns: list[str] | tuple[str, ...]) -> dict[str, list[float]]:
    """A samples file's *columns* (more may be there), as lists of floats.
    Raises :class:`StageError` for a missing version line, column or
    number."""
    path = Path(path)
    if not path.is_file():
        raise StageError(f"no samples file {path}")
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != SAMPLES_HEADER:
        raise StageError(f"{path}: the first line must be {SAMPLES_HEADER!r}")
    table = list(csv.reader(lines[1:]))
    if not table:
        raise StageError(f"{path}: no header row")
    head = [h.strip() for h in table[0]]
    missing = [c for c in columns if c not in head]
    if missing:
        raise StageError(f"{path}: no column {', '.join(missing)} (has {', '.join(head)})")
    out: dict[str, list[float]] = {c: [] for c in columns}
    for n, row in enumerate(table[1:], start=3):
        if not row:
            continue
        for c in columns:
            try:
                out[c].append(float(row[head.index(c)]))
            except (ValueError, IndexError) as e:
                raise StageError(f"{path}:{n}: column {c}: {e}") from None
    return out
