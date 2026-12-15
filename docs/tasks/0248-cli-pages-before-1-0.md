# 0248 — The `hexmesh` command before 1.0: `advise`'s inputs written down, a chapter for people first, named outlets in the example, "did you mean"

- **Status:** done (before 1.0)
- **Decision:** [0080](../decisions/0080-user-guide-before-1-0-promise-one-way-in.md)
  (fifth extension, 2026-12-14); [0061](../decisions/0061-cli-ergonomics.md)
  (the CLI's front door); [0040](../decisions/0040-user-agents-network-design-and-resolution.md)
  (the advisor's inputs); [0053](../decisions/0053-api-hardening-before-freeze.md)
  and [0042](../decisions/0042-road-to-1-0.md) (between 0.9.0 and 1.0.0,
  fixes only: no new command or option)
- **Depends on:** none.  Coordinate with [0243](0243-user-guide-before-1-0.md)
  (done; it edited `GUIDE.md` and the path pages, not `cli.md`).
- **Blocks:** [0236](0236-releases-0-9-and-1-0.md) part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The design session's review of the CLI (2026-12-14, decision
0080's fifth extension) found the output excellent: Markdown tables
that read in a terminal, a **Next:** block after every command, errors
with a code and a fix.  But `advise`, the command for "how fine should
my mesh be?", can't be used from the command line without the Python
API: its inputs file is described nowhere a CLI user looks, and its
error's "fix" names the file the user doesn't have.  The chapter shows
no output and opens with the agents' loop; the shipped example's
outlets are `port4` and `port5`; a typo gets argparse's raw list.

**Where.**  `hexmesh/agent/cli.py`, `hexmesh/agent/_commands.py`,
`hexmesh/agent/_advise.py` (the inputs' fields and defaults: read
them, don't change them), `hexmesh/examples/networks/example.json`,
`docs/guide/cli.md`, `docs/api/agent.md` (if it shows the inputs),
`tests/data/cli/*.md` (golden outputs), the CLI tests under
`tests/agent/`, `hexmesh/errors.py` and `docs/api/errors.md` if a code
is added, `docs/api-1.0.json` (codes only).

**Do.**
1. **`advise`'s inputs, written down.**
   - `cli.md`: a section *The advisor's inputs* with a minimal file
     (the fluid and a velocity, as `{"fluid": "water", "flow":
     {"velocity": 0.005}}`) and a full one (accuracy class, cell
     budget, wall treatment, and whatever else `_advise.py` reads),
     each field in a table: name, meaning, unit, default, allowed
     values.  Take them from the code and its schema, not from memory;
     a test checks the table's fields against the code's.
   - `advise --help`: one more example line, inline JSON if `--inputs`
     accepts it, or "inputs.json: {…}" as text if only a file.
   - The error when `--inputs` is missing: the minimal file's contents
     as text to copy, and a link to the section.  If a code for "a
     required option is missing" fits better than
     `cli_input_unreadable`, add one (codes may be added, 0053); else
     keep the code and fix the message.
   - Check `hexmesh manifest` describes the inputs for agents (it
     should already); say what it does under *Agent notes*.
2. **The chapter for people first.**  `cli.md` in this order:
   - one sentence on what the command is; then *Try it*: the start
     screen's three commands, each with its real output (the start
     screen in brief, `estimate example`, `describe example`), from
     the golden files so they can't drift (a test, or generate them);
   - the commands table; the advisor's inputs (step 1); the PCF note;
   - then *For agents and scripts*: `--json`, the envelope, the loop
     diagram, the agent session;
   - *Old names* (`validate`, `hexmesh-study`) at the end.
3. **Named outlets in the example.**  `example.json`'s two outlets get
   names (`main_end`, `branch_end`, as the README's tee).  Update the
   golden files and every page that shows the example's output.  The
   example's group names change: a CHANGELOG *Behaviour* line.
   Check the start screen's text still matches.
4. **"Did you mean".**  A mistyped command gets "unknown command
   'estimat'; did you mean `estimate`?" (difflib, or argparse's
   `suggest_on_error` where the Python version has it; one way for all
   supported versions), with the **Next:** block.  The old name
   `validate` works but isn't listed among the choices or in the help.
5. **Plain words in two places.**
   - `--spec`'s help says what it takes: a file path, JSON text, or
     either (check the code).
   - A missing network file: "no file `nope.json` (looked in
     `<current folder>`)", not Python's `[Errno 2]` text.
6. CHANGELOG *Unreleased*: one *Docs* line and one *Behaviour* line
   (the example's outlet names; the error texts).

**Accept.**
- A reader of `cli.md` alone can write an inputs file and run `advise`
  (the minimal example, run as shown, gives a table; a test runs it).
- `advise` without `--inputs` prints a file to copy.
- `cli.md` shows real output before the agents' material; the samples
  come from the golden files or a test keeps them equal.
- `describe example` shows `main_end` and `branch_end`.
- `hexmesh estimat example` suggests `estimate`; `validate` isn't in
  the listed choices and still runs.
- `docs/api-1.0.json` changes only by an added code, if any; no
  command or option added or removed.
- The agent tests, the docs tests and the fast suite pass.

## Agent notes

- **`hexmesh manifest` doesn't describe the advisor's inputs.**  Its
  `advise` section holds the calibration (classes, rule, scope), not the
  fields.  An agent learns them from `--inputs`' help (in the manifest's
  `commands`, now naming every field) and from the error when they are
  wrong.  Adding an `inputs` key to the manifest is new output.  Between
  0.9 and 1.0 that is for design to allow (proposed follow-up below).
- **`validate`** keeps its subparser, so `hexmesh validate --help` and
  the manifest work as before.  It is given no `help=`, so argparse
  leaves it out of the help's list.  The mistyped-command check runs
  before argparse, so argparse's own "choose from" list never shows.
- **The missing `--inputs` error** keeps `cli_input_unreadable` (the
  other missing options use it too).  Its message carries the smallest
  file and the link to the chapter's section.
- **The inventory** (`docs/api-1.0.json`) records each option's help
  text, so step 5's `--spec` wording and the new `--inputs` wording
  change it as well as the added code.  No command or option is added
  or removed.
- **Samples:** the chapter marks each output block with an HTML comment
  (`<!-- output: tests/data/cli/describe.md -->`).  A test compares the
  block with that snapshot.  Essens lints the comments as
  `HtmlNotRead` (a warning) and leaves them out of the page.

## Questions for design

## Outcome

Done 2026-12-15.

- **The chapter** (`docs/guide/cli.md`), in this order:
  - *Try it*: the start screen's *Try it* part, then `estimate example`
    and `describe example`, each with its real output from the snapshots;
  - *The commands*;
  - *The advisor's inputs*: the smallest file, its real output, a file
    with every field, and a table of the six fields with meaning, unit,
    default and allowed values;
  - *A PCF file*;
  - *For agents and scripts*, with *The loop*;
  - *An agent session* (unchanged);
  - *Old names*.
  The README's links to `#the-loop` and `#an-agent-session` still
  resolve.
- **`advise`:** its `--help` ends with the smallest file and where every
  field is described.  Without `--inputs`, the error prints that file
  and the link.
- **Named outlets:** `example.json` names interfaces 4 and 5 `main_end`
  and `branch_end`; the `describe` snapshot shows them.  No other page
  showed `port4`/`port5` for this network (the code_saturne and gallery
  hits are other networks).
- **"Did you mean":** `hexmesh estimat example` gives "unknown command
  'estimat'; did you mean `estimate`?".  The fix and **Next:** say
  `hexmesh estimate example`; exit 1; new code `cli_command_unknown`
  (`hexmesh/errors.py`, the errors page).  `difflib` serves every
  Python version.  `validate` runs but isn't in the help or the
  suggestion list.
- **Plain words:** `--spec` says "a JSON file holding a PipeSpec
  description, or a list of …".  A missing network file says "no file
  `nope.json` (looked in `<folder>`)".
- **Tests:** `tests/agent/test_cli.py` has 8 new tests.  They cover the
  minimal advise run (snapshot `advise-minimal.md`), the missing
  `--inputs` error, the suggestion and the `validate` alias, the help
  without `validate`, and the missing file.  For the chapter: its
  outputs equal the snapshots; output comes before the agents'
  material; the inputs table names exactly what `_advise._inputs`
  reads, and both files run.  `test_readme.py`'s session extract stops
  at the next section.  `test_docs_form.py`: `cli.md`'s ceiling is
  lowered from 18.3 to 12.0, as the ratchet asks (11.5 now).
- **Runs:** agent and docs tests 652 passed, 29 skipped.  The site builds
  with its links and anchors checked; ruff and mypy are clean.
- **Proposed follow-up (design):** an `inputs` section in `hexmesh
  manifest`'s `advise` entry, from the same table, for agents.

