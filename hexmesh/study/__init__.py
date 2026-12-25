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
Study runner (decision 0025): one study file → many variants, checked in
seconds, meshed in parallel jobs, recorded in one manifest.

    python3 -m hexmesh.study run study.json [--stage preflight|mesh] [--jobs N]
                                            [--keep-going]
    python3 -m hexmesh.study status study.json
    python3 -m hexmesh.study export study.json

The study file is described in ``hexmesh.study.definition``, sampling in
``hexmesh.study.sampling``, the stages in ``hexmesh.study.stages`` and
the manifest and aligned export in ``hexmesh.study.manifest``.  The
runner uses only the public ``Assembly`` API and the JSON description.
From Python::

    from hexmesh.study import load_study, run
    rows = run(load_study("study.json"), jobs=2)
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable

from ..types import JSONObject

from .definition import Study, StudyError, canonical, load_study, variant_hash
from . import manifest
from .manifest import export, read_manifest, write_manifest
from .sampling import variants
from .stages import (
    case_stage, failure_table, load_case_run, load_results, mesh, other_runs,
    preflight, run_stage, topology_groups, topology_key,
)
from .stages import variant_dir

STAGES = ("preflight", "mesh", "case", "run")

__all__ = ["Study", "StudyError", "PreflightFailed", "case_stage", "run_stage", "other_runs",
           "load_study", "variants", "variant_hash", "preflight",
           "mesh", "run", "status", "export", "topology_key", "canonical", "STAGES"]
# warm_start and topology_groups (task 0266) are importable, not promised
# for 1.0 (decision 0084 point 4): outside __all__ and docs/api-1.0.json.


class PreflightFailed(StudyError):
    """Preflight found failing variants; nothing was meshed."""

    def __init__(self, rows: list[JSONObject]) -> None:
        self.rows = rows
        n = sum(r["status"] == "preflight_failed" for r in rows)
        super().__init__(f"preflight: {n} of {len(rows)} variant(s) failed; nothing meshed "
                         f"(--keep-going meshes the rest)\n{failure_table(rows)}",
                         code="preflight_failed", value=n, limit={"max": 0})


def last_stage(study: Study) -> str:
    """The last stage the study file configures: run, case or mesh."""
    return "run" if study.run else "case" if study.case else "mesh"


def run(study: Study, stage: str | None = None, *, jobs: int | None = None,
        keep_going: bool = False, log: Callable[[str], object] | None = None,
        force: bool = False) -> list[JSONObject]:
    """Run the stages up to *stage* (default: the study's last); write the
    manifest; return the rows.

    Raises ``PreflightFailed`` (after writing the manifest) if a variant
    fails preflight, unless *keep_going*.  The run stage refuses while
    another session's pytest or OpenFOAM runs are active, unless *force*.
    """
    stage = stage or last_stage(study)
    if stage not in STAGES:
        raise StudyError(f"stage must be one of {STAGES}, got {stage!r}",
                         code="option_invalid", where={"field": "stage"}, value=stage,
                         limit=list(STAGES))
    if stage == "case" and not study.case or stage == "run" and not study.run:
        raise StudyError(f"the study file has no {stage!r} block",
                         code="study_stage_missing", where={"field": stage})
    say = log or (lambda *a: None)
    started = manifest.versions()        # the code that runs, before HEAD can move (task 0184)
    rows = preflight(study)
    cells = sum(r["cells"] or 0 for r in rows)
    groups = topology_groups(rows)
    say(f"preflight: {len(rows)} variant(s), {cells} cells, "
        f"{sum(r['status'] == 'preflight_failed' for r in rows)} failed, "
        f"{groups} topology group{'' if groups == 1 else 's'}")
    failed = any(r["status"] == "preflight_failed" for r in rows)
    later = STAGES.index(stage)
    if later >= 1 and (keep_going or not failed):
        done = mesh(study, rows, jobs=jobs)
        say(f"mesh: {len(done)} meshed, {len(rows) - len(done)} skipped or failed preflight")
    else:
        load_results(study, rows)
    if later >= 2 and (keep_going or not failed):
        done = case_stage(study, rows, jobs=jobs)
        say(f"case: {len(done)} made")
    if later >= 3 and (keep_going or not failed):
        try:
            done = run_stage(study, rows, jobs=jobs, force=force)
        except StudyError:
            write_manifest(study, rows, started)
            raise
        say(f"run: {len(done)} run")
    load_case_run(study, rows)
    write_manifest(study, rows, started)
    if failed and not keep_going:
        raise PreflightFailed(rows)
    return rows


def status(study: Study) -> Counter:
    """Count the study's variants by their status in its manifest."""
    return Counter(r["status"] for r in read_manifest(study)["variants"])


# importable, not in __all__ (task 0266, decision 0084: not promised for 1.0)
def warm_start(study: Study, source: str, target: str) -> list[str]:
    """``hexmesh study warm-start`` (task 0266): copy variant *source*'s
    latest fields into variant *target*'s initial time.  Each is a hash
    from the manifest, or a unique prefix of one.  Refuses when their
    topology keys differ, before reading either case, then as
    ``hexmesh.study.openfoam.warm_start`` refuses.  Returns the fields
    copied.  Not promised for 1.0 (decision 0084)."""
    from .openfoam import warm_start as copy_fields
    rows = read_manifest(study)["variants"]

    def find(prefix: str, what: str) -> JSONObject:
        hits = [r for r in rows if r["hash"].startswith(prefix)]
        if len(hits) != 1:
            raise StudyError(f"{what} {prefix!r} matches {len(hits)} variants of the manifest",
                             code="option_invalid", where={"field": what}, value=prefix,
                             limit=[r["hash"] for r in rows][:20])
        return hits[0]

    a, b = find(source, "source"), find(target, "target")
    if a["topology"] is None or a["topology"] != b["topology"]:
        raise StudyError(f"warm start: variants {a['hash']} and {b['hash']} have topology keys "
                         f"{a['topology']} and {b['topology']}; their cells don't line up",
                         code="topology_key_mismatch", where={"field": "target"},
                         value=b["topology"], limit=a["topology"])
    return copy_fields(variant_dir(study, a["hash"]) / "case",
                       variant_dir(study, b["hash"]) / "case")
