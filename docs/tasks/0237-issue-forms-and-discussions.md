# 0237 — Issue forms, Discussions and a code of conduct

- **Status:** ready
- **Decision:** [0077](../decisions/0077-reach-at-1-0.md) item 2
- **Depends on:** none.
- **Blocks:** 0236 part B.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  A newcomer with a question or a mesh that fails has nowhere
shaped to say it: no issue forms, Discussions off, no code of conduct
(decision 0077's context).  A bug report without the versions and the
input can't be reproduced, and `hexmesh doctor` already prints the
versions.

**Where.**  `.github/ISSUE_TEMPLATE/` (new), `CODE_OF_CONDUCT.md` (new),
`CONTRIBUTING.md`, `README.md` (its *Contributing* or *Licence* area),
`tests/project/` (a check that the forms parse).

**Do.**
1. **Three issue forms** (GitHub's YAML issue forms):
   - **Bug:** what you ran, what happened, what you expected;
     `hexmesh doctor` output (required, a code block); hexmesh version;
     optional attachment of the spec or script.
   - **"My network won't mesh":** the spec file, PCF file or script
     (required); the error or a picture of the bad cells;
     `hexmesh doctor` output; what you tried (`hexmesh check`,
     `advise`).
   - **Feature request:** the network or fitting you need, a sketch or
     PCF if you have one, which solver.
2. **`config.yml`:** blank issues off; links to Discussions *Q&A* ("a
   question about using hexmesh"), to the guide, and to
   `validation/VOLUNTEERS.md` for volunteer runs.
3. **`CODE_OF_CONDUCT.md`:** Contributor Covenant 2.1 adopted by
   reference, a few lines, with the maintainer's GitHub profile as the
   contact (no email address in the file).  Link it from
   `CONTRIBUTING.md`.
4. **The README:** one line where it says how to contribute: questions
   in Discussions, bugs as issues (link the chooser).
5. **A test** that each form is valid YAML with `name`, `description`
   and `body`, and that every `required` field has a label.
6. **For the user** (write it under *Outcome* as a to-do, not done by
   the agent): Settings → General → Features → Discussions on; then in
   Discussions keep *Q&A* and *Show and tell*, and remove the other
   default categories if wanted.

**Accept.**
- New issue on GitHub shows the three forms and the links; a blank issue
  isn't offered.
- The test passes; the site build still passes (the new `.md` file is
  rendered).

**Out of scope.**  Labels and triage rules; issue bots.

## Agent notes

## Questions for design

## Outcome
