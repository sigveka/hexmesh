# 0175 — Volunteer runs record the machine and the solver time

- **Status:** done
- **Decision:** [0044](../decisions/0044-volunteer-runs.md), its note of
  2026-11-18 (the machine recorded automatically)
- **Depends on:** none.  It touches `PeakMemory`'s neighbour in
  `validation/volunteer.py`, as task 0174 does: do them one after the
  other, not in parallel.
- **Blocks:** the next volunteer tag.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The first volunteer run (task 0173) recorded its machine as
free text typed afterwards.  Its `wall_s` (12 730 s) counted sleep and
restarts, against about 4 190 s of solving.  Times from different
volunteers can't be compared that way (decision 0044's note).

**Where.**  `validation/volunteer.py` (`cmd_run`, `cmd_collect`,
`check`, the state file in the run directory);
`validation/contrib.schema.json`; the credit in RESULTS.md and the
`VOLUNTEERS.md` generator if they show the machine;
`tests/test_volunteer.py`.

**Do.**
1. **`machine()`:** one self-contained function in `validation/`, with
   no new dependency.  It returns the allow-listed record, and nothing
   else:
   - `os`: name, version and release as `platform` gives them (e.g.
     "Windows 11 10.0.26100"), and `arch` (`platform.machine()`);
   - `cpu`: the model string.  Linux: `/proc/cpuinfo`'s `model name`.
     macOS: `sysctl -n machdep.cpu.brand_string`.  Windows: the
     registry's `ProcessorNameString` (`winreg`).  `null` when none of
     them works;
   - `logical_cpus` (`os.cpu_count()`), and `memory_gb`.  Linux:
     `/proc/meminfo`.  macOS: `sysctl hw.memsize`.  Windows:
     `GlobalMemoryStatusEx` through `ctypes`;
   - `engine`, for `docker:` runners only, from `docker info --format
     '{{json .}}'`: `NCPU`, `MemTotal` in GB, `OperatingSystem` (e.g.
     "Docker Desktop", "Rancher Desktop WSL Distribution") and
     `ServerVersion`.  `null` for the other runners, or when
     `docker info` fails;
   - `scheduler`: `{"nodes": …, "tasks": …}` from
     `SLURM_JOB_NUM_NODES` and `SLURM_NTASKS` when set, else `null`;
   - every probe has a short timeout.  A failing probe gives `null` for
     its field, never an error.  Start programs the PATH-safe way
     (task 0173).
2. **`run` records it** in the run directory's state at each start, so
   on a cluster it is the compute node.  Keep the distinct records: a
   run resumed on another node adds one.
3. **Solver time:** `solve_s`, the sum over the run's solver chunks of
   each log's last `ClockTime`.  Say which logs, and how a chunk that
   was stopped counts (its last `ClockTime` line).  `wall_s` is
   unchanged.  If a driver's logs don't allow it (other drivers than the
   helical pipe's), `solve_s` is `null`; list which under *Agent notes*.
4. **`collect`** prints the machine record(s) and `solve_s` before it
   writes the file, then writes them under `run` (`machine`: a list of
   records; `solve_s`).  `--no-machine` leaves the records out.
   `--machine` stays as the label in `contributor`.
5. **Schema:** both fields optional, the file format still version 1.
   `additionalProperties: false` inside the machine record, so a field
   not on the allow-list fails the schema.  Strings have length limits.
6. **`check` and `--merge`:** a missing record is a note in the report,
   not a rejection.  The merge stores the record(s) and `solve_s` with
   the level.  The RESULTS.md credit line uses the label if there is one,
   else a short form from the record ("Intel Core Ultra 7 265HX, 20
   CPUs, 64 GB; Docker Desktop VM 20 CPUs, 31 GB; Windows 11").
7. **Re-collect nothing.**  The stored Re 3000 n_arc 24 level keeps its
   label.  Don't add a record after the fact.
8. **Tests:**
   - `machine()` with each probe faked absent gives `null`s, not errors;
   - its keys equal the allow-list exactly;
   - a fake `docker info` gives the engine fields;
   - the Slurm variables are read;
   - `collect --no-machine` writes no record;
   - an old-format contribution (no record) passes `check` with the note;
   - the schema rejects a record with an extra key such as `hostname`.
   - Run `machine()` once for real on Linux and record its output under
     *Agent notes*.  The user's Windows session can add a Windows one,
     or say it wasn't run.
9. VOLUNTEERS.md (through its generator) and CHANGELOG: one line each
   saying what is recorded, what isn't, and `--no-machine`.

**Accept.**
- A volunteer file from `collect` carries the record and `solve_s`, and
  `check` and `--merge` store them.
- Old-format files still pass `check`.
- No field outside the allow-list can reach the file (the schema test).
- The full suite passes.

**Out of scope.**  Benchmarks or normalised speeds across machines;
recording the GPU; the 0030 suite's use of the record (decision 0044's
note: a 1.x addition if asked).

## Agent notes

**`machine()`** is `validation/tools/machine.py` (loaded like
`results.py`, `volunteer.machine_module()`).  Keys exactly `FIELDS`: `os`,
`arch`, `cpu`, `logical_cpus`, `memory_gb`, `engine` (`cpus`,
`memory_gb`, `name`, `version`), `scheduler` (`nodes`, `tasks`).  Each
probe is wrapped: any exception gives `None`.  Programs (`sysctl`,
`docker info`) go through `openfoam._spawnable` with a 10 s timeout.
`docker info`'s own `Name` (the host name) is never read.  Strings are
cut to 200 characters, the schema's limit.

**`run`** appends the record to the state's `machine` list at each
start, unless an identical one is there.  **`collect`** prints `solve_s`
beside `wall_s`, and each record (short form and JSON) before writing;
`--no-machine` (also on `python3 -m validation run`) leaves it out.
**`check`** notes a missing record; `--merge` stores `machine_record`
and `solve_s` under `environment.contributed`.  The `--machine` label
stays `contributed.machine`.  The credit line (`python3 -m validation
show`, the level table) adds ", on `<label>`", else the first record's
short form.  RESULTS.md has no credit line today, so nothing changed
there.  The stored Re 3000 n_arc 24 level is untouched and still shows
its label.

**`solve_s`** is a driver's optional `solve_s(level, d)`:
- helical pipe: each chunk's last `ClockTime` (each chunk restarts the
  solver).  Chunks are split on the log's `Exec :` line, over
  `log.simpleFoam.all` (finished chunks) and the new
  `log.simpleFoam.stopped`.  The chunk loop appends a chunk's partial
  `log.simpleFoam` there when it is stopped (SIGTERM is `sys.exit`, so
  the handler runs; a SIGKILL loses that chunk).  A mapped start's
  source time is stored in `source.json` (`solve_s`) before its
  directory is deleted, and added;
- Poiseuille try-out: `log.simpleFoam`'s last `ClockTime`.  A stopped
  attempt is overwritten when it starts again, so only the last
  attempt counts;
- **turbulent bend: `null`.**  The steady levels run in `solve()` and
  the time-accurate ones in `transient_run`, whose source run is
  deleted after mapping; neither keeps a per-chunk clock today.  A
  follow-up.

**`machine()` on Linux** (this machine, runner `docker:…`, 2026-11-30):

```
{"os": "Linux 7.2.6-76070206-generic #202609141300~1792433904~24.04~141c6f5 SMP PREEMPT_DYNAMIC Mon O",
 "arch": "x86_64", "cpu": "Intel(R) Core(TM) i5-8350U CPU @ 1.70GHz",
 "logical_cpus": 8, "memory_gb": 16.5,
 "engine": {"cpus": 8, "memory_gb": 16.5, "name": "Pop!_OS 24.04 LTS", "version": "29.1.3"},
 "scheduler": null}
```

On Linux the engine is the host itself (same CPUs and memory), so the
short form leaves out the VM part: "Intel(R) Core(TM) i5-8350U CPU @
1.70GHz, 8 CPUs, 16.5 GB; Linux 7.2.6-76070206-generic".  `platform.version()`
on Linux is the kernel build string, long but harmless.  A Windows run
was not made here.

## Questions for design

## Outcome

- **Status:** done.
- **Files:** `validation/tools/machine.py` (new), `validation/volunteer.py`
  (`run`, `collect`, `check`, `--no-machine`, the page text),
  `validation/cli.py` (`--no-machine`, the credit line),
  `validation/contrib.schema.json` (`solve_s`, `machine`; still version 1),
  `validation/helical_pipe/run.py` and `validation/poiseuille/run.py`
  (`solve_s`), `validation/VOLUNTEERS.md` (regenerated), CHANGELOG,
  `tests/test_volunteer.py` (+16 tests).
- **Tests:** volunteer 78; volunteer, architecture and validation files 391
  passed; ruff and mypy clean.  The full suite is left to CI (the user
  asked not to run it locally).
- **Follow-ups:** `solve_s` for the turbulent bend; a `machine()` run on
  Windows (the user's session) to record its output here.
