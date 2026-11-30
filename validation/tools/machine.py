"""The machine a volunteer run ran on: an allow-listed record (task 0175,
decision 0044's note of 2026-11-18).

:func:`machine` returns :data:`FIELDS` and nothing else: no host name, no
user name, no paths.  Each field comes from one probe with a short
timeout; a probe that fails gives ``None`` for its field, never an error.
Programs start the PATH-safe way (``openfoam._spawnable``, task 0173: on
Windows ``gmsh.initialize()`` replaces the native ``PATH``).  No
dependency beyond the standard library.
"""
from __future__ import annotations

import json
import os
import platform
import re
import subprocess
import sys
from pathlib import Path

#: the record's keys, all of them (the schema's ``additionalProperties:
#: false`` holds a contribution to the same list)
FIELDS = ("os", "arch", "cpu", "logical_cpus", "memory_gb", "engine", "scheduler")
#: the engine record's keys (``docker info``)
ENGINE_FIELDS = ("cpus", "memory_gb", "name", "version")
#: seconds a probe may take
TIMEOUT = 10
#: longest string kept in a field (the schema's ``maxLength``)
MAX_TEXT = 200


def _text(value) -> str | None:
    """*value* as a trimmed one-line string of at most :data:`MAX_TEXT`
    characters; ``None`` when empty."""
    if value is None:
        return None
    text = " ".join(str(value).split())[:MAX_TEXT]
    return text or None


def _output(argv: list[str]) -> str | None:
    """*argv*'s standard output, or ``None`` if it can't start, fails or
    times out."""
    from hexmesh.study.openfoam import _spawnable
    try:
        run = subprocess.run(_spawnable(argv), capture_output=True, text=True,
                             timeout=TIMEOUT)
    except (OSError, subprocess.SubprocessError):
        return None
    return run.stdout if run.returncode == 0 else None


def os_name() -> str | None:
    """The OS as ``platform`` names it: system, release, version (e.g.
    "Windows 11 10.0.26100")."""
    return _text(" ".join(p for p in (platform.system(), platform.release(),
                                      platform.version()) if p))


def cpu_model() -> str | None:
    """The CPU's model string: Linux ``/proc/cpuinfo``, macOS ``sysctl``,
    Windows the registry."""
    if sys.platform.startswith("linux"):
        try:
            text = Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        m = re.search(r"^(?:model name|Model)\s*:\s*(.+)$", text, re.M)
        return _text(m[1]) if m else None
    if sys.platform == "darwin":
        return _text(_output(["sysctl", "-n", "machdep.cpu.brand_string"]))
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as key:
                return _text(winreg.QueryValueEx(key, "ProcessorNameString")[0])
        except OSError:
            return None
    return None


def memory_gb() -> float | None:
    """The host's memory in GB (10⁹ bytes): Linux ``/proc/meminfo``,
    macOS ``sysctl hw.memsize``, Windows ``GlobalMemoryStatusEx``."""
    if sys.platform.startswith("linux"):
        try:
            text = Path("/proc/meminfo").read_text(encoding="utf-8")
        except OSError:
            return None
        m = re.search(r"^MemTotal:\s+(\d+) kB", text, re.M)
        return round(int(m[1]) * 1024 / 1e9, 1) if m else None
    if sys.platform == "darwin":
        out = _output(["sysctl", "-n", "hw.memsize"])
        try:
            return round(int(out.strip()) / 1e9, 1) if out else None
        except ValueError:
            return None
    if sys.platform == "win32":
        try:
            import ctypes

            class Status(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong),
                            ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong),
                            ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong),
                            ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            status = Status()
            status.dwLength = ctypes.sizeof(Status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):  # type: ignore[attr-defined]  # Windows only
                return round(status.ullTotalPhys / 1e9, 1)
        except (OSError, AttributeError):
            return None
    return None


def engine(runner: str) -> dict | None:
    """For a ``docker:`` runner, the engine's own CPUs, memory, name and
    version from ``docker info`` (the VM the solver runs in, on Docker
    Desktop or Rancher Desktop); ``None`` for other runners or when
    ``docker info`` fails."""
    if not runner.startswith("docker"):
        return None
    out = _output(["docker", "info", "--format", "{{json .}}"])
    try:
        info = json.loads(out) if out else None
    except json.JSONDecodeError:
        return None
    if not isinstance(info, dict):
        return None
    cpus, mem = info.get("NCPU"), info.get("MemTotal")
    return {"cpus": cpus if isinstance(cpus, int) else None,
            "memory_gb": round(mem / 1e9, 1) if isinstance(mem, (int, float)) else None,
            "name": _text(info.get("OperatingSystem")),
            "version": _text(info.get("ServerVersion"))}


def scheduler() -> dict | None:
    """Slurm's allocation, ``{"nodes", "tasks"}`` from
    ``SLURM_JOB_NUM_NODES`` and ``SLURM_NTASKS``; ``None`` outside Slurm."""
    def count(name):
        try:
            return int(os.environ[name])
        except (KeyError, ValueError):
            return None
    nodes, tasks = count("SLURM_JOB_NUM_NODES"), count("SLURM_NTASKS")
    return None if nodes is None and tasks is None else {"nodes": nodes, "tasks": tasks}


def machine(runner: str) -> dict:
    """The record for a run with *runner*: :data:`FIELDS`, each ``None``
    when its probe fails."""
    def safe(probe, *args):
        try:
            return probe(*args)
        except Exception:                  # a probe never stops a run
            return None
    return {"os": safe(os_name), "arch": safe(lambda: _text(platform.machine())),
            "cpu": safe(cpu_model), "logical_cpus": safe(os.cpu_count),
            "memory_gb": safe(memory_gb), "engine": safe(engine, runner),
            "scheduler": safe(scheduler)}


def short(record: dict) -> str:
    """A credit line's short form: "Intel Core Ultra 7 265HX, 20 CPUs,
    64 GB; Docker Desktop VM 20 CPUs, 31 GB; Windows 11"."""
    host = ", ".join(x for x in (record.get("cpu"),
                                 record.get("logical_cpus") and f"{record['logical_cpus']} CPUs",
                                 record.get("memory_gb") and f"{record['memory_gb']:g} GB") if x)
    eng = record.get("engine") or {}
    if (eng.get("cpus"), eng.get("memory_gb")) == (record.get("logical_cpus"),
                                                    record.get("memory_gb")):
        eng = {}                          # the host's own engine (Linux): no VM to name
    vm = " ".join(x for x in (eng.get("name"), "VM" if eng else None,
                              eng.get("cpus") and f"{eng['cpus']} CPUs") if x)
    if eng.get("memory_gb"):
        vm += f", {eng['memory_gb']:g} GB"
    osn = " ".join((record.get("os") or "").split()[:2])
    return "; ".join(x for x in (host, vm, osn) if x) or "an unrecorded machine"
