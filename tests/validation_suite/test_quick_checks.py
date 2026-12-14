"""The quick validation checks' calls still parse (task 0242).

The quick checks need OpenFOAM, so CI doesn't run them
(``docs/RELEASING.md`` §4).  Here each driver's own ``main(argv)`` parses
its check's arguments (``validation/tools/quick_checks.py``), and stops
there: a renamed or dropped option fails at once, not at the next
release.  The stenosis's check had been broken that way for two weeks
(``--end-time``, found at 0.9.0).
"""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from validation.tools import quick_checks as qc   # noqa: E402


class _Parsed(Exception):
    """Raised once the driver's arguments are parsed: nothing runs."""


def _parse(name: str, monkeypatch, tmp_path) -> argparse.Namespace:
    """Run check *name*'s driver ``main`` until it has parsed its arguments."""
    path = qc.script(name)
    spec = importlib.util.spec_from_file_location(f"quick_check_{name}", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    monkeypatch.syspath_prepend(str(path.parent))
    spec.loader.exec_module(module)
    real = argparse.ArgumentParser.parse_args

    def parse_then_stop(self, args=None, namespace=None):
        raise _Parsed(real(self, args, namespace))

    monkeypatch.setattr(argparse.ArgumentParser, "parse_args", parse_then_stop)
    with pytest.raises(_Parsed) as got:
        module.main(qc.args(name, tmp_path, tmp_path / "results.json"))
    return got.value.args[0]


@pytest.mark.parametrize("name", sorted(qc.CALLS))
def test_every_quick_check_s_options_are_accepted(name, monkeypatch, tmp_path):
    ns = _parse(name, monkeypatch, tmp_path)
    assert Path(ns.work) == tmp_path


def test_a_dropped_option_fails(monkeypatch, tmp_path):
    """Planted: the stenosis's check with an option its driver doesn't have."""
    calls = dict(qc.CALLS)
    script, argv = calls["stenosis"]
    monkeypatch.setitem(qc.CALLS, "stenosis", (script, (*argv, "--no-such-option")))
    with pytest.raises(SystemExit) as e:
        _parse("stenosis", monkeypatch, tmp_path)
    assert e.value.code == 2


def test_releasing_names_the_table_and_the_test():
    text = (ROOT / "docs" / "RELEASING.md").read_text(encoding="utf-8")
    assert "validation/tools/quick_checks.py" in text and "test_quick_checks.py" in text
