# 0248 — The `hexmesh` command before 1.0: `advise`'s inputs written down, a chapter for people first, named outlets in the example, "did you mean"

- **Status:** ready (before 1.0)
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

## Questions for design

## Outcome
