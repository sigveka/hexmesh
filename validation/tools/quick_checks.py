"""The quick validation checks' driver calls, in one place (task 0242).

``tests/validation_suite/test_validation.py`` runs each with OpenFOAM
(``pytest -m openfoam``, ``docs/RELEASING.md`` §4); CI can't, so
``tests/validation_suite/test_quick_checks.py`` checks here, without
OpenFOAM, that each driver still accepts every option its call passes.
The stenosis's quick check had been broken for two weeks that way: its
driver lost ``--end-time`` (found at release 0.9.0, task 0236).
"""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

#: check → (the driver, relative to the repository, its arguments);
#: ``{work}`` and ``{json}`` are the run's work directory and results file
CALLS: dict[str, tuple[str, tuple[str, ...]]] = {
    "poiseuille": ("validation/poiseuille/run.py", ("--work", "{work}", "--json", "{json}")),
    "heated_rod": ("validation/heated_rod/run.py",
                   ("--levels", "1", "--work", "{work}", "--json", "{json}")),
    "layered_conduction": ("validation/layered_conduction/run.py",
                           ("--levels", "1", "--work", "{work}", "--json", "{json}")),
    "stenosis": ("validation/stenosis/run.py",
                 ("--levels", "coarse", "--no-reference", "--end-time", "10",
                  "--work", "{work}", "--json", "{json}")),
    "womersley": ("validation/womersley/run.py",
                  ("--levels", "k1", "--work", "{work}", "--json", "{json}")),
    "stenosis_pulsatile": ("validation/stenosis_pulsatile/run.py",
                           ("--levels", "coarse", "--periods-max", "1",
                            "--work", "{work}", "--json", "{json}")),
    "rect_duct": ("validation/rect_duct/run.py",
                  ("--ratios", "1", "--levels", "1", "--work", "{work}",
                   "--meshes", "oh", "cartesian", "h", "--json", "{json}")),
}


def script(name: str) -> Path:
    return ROOT / CALLS[name][0]


def args(name: str, work: Path | str, json: Path | str) -> list[str]:
    """Check *name*'s arguments, for *work* and *json*."""
    return [a.format(work=work, json=json) for a in CALLS[name][1]]
