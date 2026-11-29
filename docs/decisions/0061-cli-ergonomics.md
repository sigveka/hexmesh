# 0061 — Two clear front doors: the `hexmesh` and `python3 -m validation` commands, Markdown output, a next step after every command; validation and volunteer levels as one story; before 1.0

- **Status:** accepted (2026-11-29, the user)
- **Date:** 2026-11-29
- **Tasks:** 0203 (the validation command), 0204 (the `hexmesh` command)

## Context

The user (2026-11-29):
- "Is the validation and volunteer cases really two sides of the same
  story?"  On the answer: "I like this organization.  Take another pass
  on the ergonomics of the CLI commands.  It should be really easy to get
  started with and use."
- Then: "This CLI rework is also a 1.0 prerequisite, the tool right now
  feels clunky and this rework should tighten it up to feel like each
  command is clear and invites you to do the next step and get
  information easily.  We also must make sure the list and other
  commands printing to the screen looks good for humans to read.
  Perhaps also use markdown syntax such that it could be put into an
  editor or pasted in an email."

**Today** (the design session, 2026-11-29):
- **`hexmesh --help`** lists nine subcommands with no descriptions,
  under "the agent tools as one CLI (task 0098, decision 0040)".  Every
  command prints the JSON envelope (decision 0040), which suits agents,
  not people.
- **The study tool** is a second program, `hexmesh-study`.
- **Validation has six ways in:** `python3 -m validation.volunteer` (7
  subcommands); `python3 -m validation.tools.recheck`, `.summary` and
  `.plots`; each case's `run.py` (the bend's has 12 flags); and
  `tools/local_check.py`.
- **A name clash:** `hexmesh validate` checks a network description.  A
  user looking for the validation cases will type it.
- **Nothing checks the setup first.**  The NumPy-2 failure (task 0196)
  and a stopped Docker show up only as solver errors.
- **Volunteers are told a separate story:** "volunteer cases", their own
  command and page.  But a volunteer level is a level of a validation
  case, run elsewhere: the same question, reference, gates, driver and
  evaluation.  Decision 0055 already made the card a property of every
  case.

## Options

- **A. Polish the help texts only.**
- **B. Two front doors, one vocabulary, Markdown output, next steps
  (chosen).**
- **C. One program for both** (`hexmesh validation …`).  Rejected: the
  installed package has no cases (decision 0054), so half the program
  would fail outside a checkout.

## Decision

**B, before 1.0.**

### One story: case → levels → where each level runs
1. A case has levels.  Each level runs **here**, as a **try-out** in CI,
   or is **open to volunteers**.  The words "volunteer case" and
   "volunteer card" go.  The phrase is "a level open to volunteers".
2. Every level's state is shown in one place, the case sheet (0199):
   run here, open, or contributed by a named volunteer, with the date.
3. `VOLUNTEERS.md` becomes a generated "help wanted" page: the open
   levels across all cases, cheapest first.  The volunteer tags and
   their instructions keep working (aliases, below).

### The validation command (a checkout; `python3 -m validation`)

| Command | Does |
|---|---|
| (none) | a start-here screen: what this is, three commands to try |
| `doctor` | checks Python, NumPy's major version, gmsh, the runner (Docker running, the image pullable, or OpenFOAM found), free disk, physical cores.  Each problem comes with how to fix it |
| `list [--open]` | every case: verdict, levels and their state, the cheapest level's measured cost.  `--open` lists only levels open to volunteers |
| `show <case>` | the case sheet in the terminal: question, verdict, gates, levels with state and cost, the command for each |
| `run <case> [--level L] [--np N]` | the stages (0198), the cheapest level by default.  It resumes when rerun, and ends with the verdict table |
| `run … --contribute` | the same, plus the machine record and the contribution file, and where to send it |
| `check <file>` | a contribution, checked as the maintainers will |
| `bundle <case>`, `compare <case> <samples.csv>` | a case in another solver (decision 0060) |
| `dev …` | the maintainers' tools (`docs`, `recheck`, `plots`, `summary`, the local check), out of the main help |

`python3 -m validation.volunteer …` stays as an alias through 1.x and
prints the new command once.  The drivers' study flags (`--family`,
`--transient`, …) become named levels on the cards, so `run.py`
options stop being taught.

### The `hexmesh` command (installed)
- `hexmesh` with no arguments shows a start-here screen.  `--help`
  gives each command a one-line purpose and an example.
- **New `hexmesh doctor`:** gmsh and its version, the optional extras.
- **`hexmesh study …`** replaces `hexmesh-study`.  The old name stays as
  a deprecated alias through 1.x (decision 0042 rule 2).
- **`hexmesh check`** becomes the name of today's `validate`, which stays
  as an alias through 1.x.  The alias makes it non-breaking.  The help
  for both points to `python3 -m validation` for the validation cases.

### Rules for both commands
1. **Output for people is Markdown:**
   - headings, pipe tables with aligned columns, `code` for commands
     and names, bullet lists;
   - it reads well in a terminal and pastes into an editor, an issue or
     an email as is;
   - `> out.md` gives a clean file. Colour and bold are added only when
     stdout is a terminal (and never with `NO_COLOR`);
   - progress, spinners and time left go to stderr.
2. **`--json` gives the envelope** (decision 0040) on every command, for
   agents and CI.
   - **Breaking, before 1.0:** the `hexmesh` command's default changes
     from JSON to Markdown.  CHANGELOG says so.  The manifest's
     `invocation` tells agents to pass `--json`.
   - An environment variable (`HEXMESH_OUTPUT=json`) sets it for a
     whole session.
3. **Every command ends with what to do next:** a short **Next:** block
   of one to three commands that follow from the result.  For example,
   after `list`: `show <cheapest case>`, `run <it>`; after a failed
   `doctor`: the fix, then `doctor` again; after `run`: `show <case>`,
   `compare`.
4. **Errors say what happened and what to do,** with the command to run.
   No stack trace unless `--debug`.
5. **Defaults need no flags for a first run:** the cheapest level;
   Docker; the physical cores, capped at the card's.
6. **The same flag means the same thing everywhere:** `--level`, `--np`,
   `--runner`, `--dir`, `--keep`, `--json`, `--debug`.
7. **Help reads like a manual:** a purpose, the arguments, one or two
   examples.  No task or decision numbers in any help or output text.
8. **Windows is first-class:** every example has a PowerShell form
   (`py -m validation …`), and paths print in the platform's style.
9. **Long runs:** each stage shows time left from the card's measured
   cost.  Ctrl-C is safe; the message says to rerun the same command to
   continue.

## Consequences

- **Tasks:**
  - **0203**, the validation command: the front door, `doctor`, `list`,
    `show`, the aliases, Markdown output, next steps.  `run`, `bundle`
    and `compare` are built in 0198/0200 and take this decision's form.
  - **0204**, the `hexmesh` command: the start-here screen and help,
    `doctor`, `study`, `check`, Markdown by default with `--json`.
  - Both before 1.0.
- **0198** builds `run` in this form.  **0199**'s sheet generator is
  shared with `show`.  **0179**'s command is replaced by 0203's.
- **Decision 0040** (the agent CLI): its envelope is unchanged and
  reached by `--json`.  The default for people changes.  A note goes on
  0040.  The manifest stays JSON: it is for agents.
- **Decision 0042:** the CLI's promise in 1.0 covers the JSON envelope,
  each command's `result`, and the command names (the aliases included).
  The Markdown layout is for people and isn't promised; it may improve
  in 1.x.
- **Harder:**
  - two output forms per command;
  - tests must check both: the JSON against its schema, the Markdown by
    snapshot;
  - aliases to carry through 1.x.
- **Future expansions:**
  - **0019** (the agent SDK) wants machine output: `--json` and the
    manifest keep it;
  - **0030** (the study suite): `hexmesh study` is its entry, and
    Markdown summaries suit study reports;
  - 0018, 0021, 0035: not affected.

## Verified vs. assumed

- **Verified (2026-11-29):**
  - `hexmesh --help` and `estimate --help` as quoted;
  - the default JSON envelope (`hexmesh schema`);
  - the validation commands taught in README, GUIDE, validation/README
    and VOLUNTEERS (22 `python3 -m validation…` forms, 4 `run.py`, 1
    local check);
  - `hexmesh validate` exists.
- **Assumed:** that agents using the CLI today can add `--json` before
  1.0.  The manifest's `invocation` tells them, and the CHANGELOG marks it
  as breaking.
