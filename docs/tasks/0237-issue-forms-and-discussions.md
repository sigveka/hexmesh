# 0237 — Issue forms, Discussions and a code of conduct

- **Status:** done (2026-12-13; the user's to-dos below)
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

Done 2026-12-13.
- **Forms (step 1):** `.github/ISSUE_TEMPLATE/bug.yml`, `meshing.yml`,
  `feature.yml`, as the task lists.  `hexmesh doctor` is required, as a
  code block (`render: text`), in the bug and meshing forms.
  - **Labels:** bug → `bug`, feature → `enhancement` (both exist).  The
    repository has no `meshing` label and creating one is a repository
    setting, so *My network won't mesh* is labelled `bug` too.  If design
    wants a separate label, the user makes it and the form's `labels`
    changes.
- **`config.yml` (step 2):** blank issues off; links to Discussions Q&A,
  `docs/GUIDE.md` and `validation/VOLUNTEERS.md`.
- **`CODE_OF_CONDUCT.md` (step 3):** Contributor Covenant 2.1 by
  reference; the contact is the maintainer's GitHub profile, no email.
  `CONTRIBUTING.md` links it, and Discussions, in its opening; its bug
  and feature sections point at the forms (`issues/new/choose`), and
  its version item now says `hexmesh doctor`.
- **README (step 4):** a row *Ask or report* in the page table at the
  end, next to *Contributing*: questions in Discussions, bugs and
  networks that won't mesh as issues from a form.
- **Test (step 5):** `tests/project/test_issue_forms.py`: the three
  forms are there; each parses, has `name`, `description`, `body`, known
  block types, unique ids, a label on every non-markdown field and at
  least one required field; the chooser has blank issues off and the
  three links; CONTRIBUTING links the code of conduct.  It reads a
  user page, so it is in `tools/ci_changes.py`'s `DOCS_TESTS`.
- **Site:** built to scratch: `CODE_OF_CONDUCT.html` is rendered (the
  site takes tracked `.md` files, under *More*), links and anchors
  checked.
- **Accept, first half (the chooser on GitHub)** can only be seen after
  the push reaches `main`: GitHub reads the forms from the default
  branch.  Checked then; see below.
- **Tests:** the forms test, `test_ci_changes.py`, `test_docs_site.py`,
  `test_docs_form.py`: 228 passed.  ruff and mypy clean.

**To-dos for the user (step 6):**
1. Settings → General → Features → tick **Discussions**.  Until then the
   chooser's Q&A link and the README's go to a 404.
2. In Discussions, keep *Q&A* and *Show and tell*; remove the other
   default categories if you like.  The links use the `q-a` category
   slug, GitHub's default for Q&A.
3. After main carries this: open *Issues → New issue* and check the
   three forms and the three links show, with no blank issue.

**2026-12-14 (design):** the user switched Discussions on.  Checked with
the GraphQL API: `hasDiscussionsEnabled` is true and the default
categories include *Q&A* with slug `q-a`, so the chooser's and README's
links resolve.  To-do 2 (pruning categories) is optional; to-do 3 (the
chooser) waits on main carrying 06ce740.

**2026-12-14 (design), accept's first half:** with main at 935062e the
user opened *Issues → New issue*: the three forms show, with no blank
issue.  The chooser's three links come back from GitHub's API
(`contactLinks`).  Every user to-do is done but the optional pruning of
Discussions categories.
