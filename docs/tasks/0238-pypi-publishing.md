# 0238 — hexmesh on PyPI: trusted publishing from the release workflow

- **Status:** blocked (on the user: a PyPI account and a pending
  publisher; step 1)
- **Decision:** [0077](../decisions/0077-reach-at-1-0.md) item 3;
  [0042](../decisions/0042-road-to-1-0.md) criterion 6
- **Depends on:** the user's step 1.
- **Blocks:** none (1.0 doesn't wait on it).  0236 part B checks its
  outcome for the README's install line.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  `pip install hexmesh` is the line most Python users try
first.  Today it fails, and the README's first command is a wheel URL
that changes with each release.  0042 ruled PyPI out only because an
account couldn't be made on 2026-11-08.  The name is free (2026-12-13).

**Where.**  `.github/workflows/release.yml`, `docs/RELEASING.md`,
`README.md` (*Get started*, *Install*), `docs/guide/install.md`,
`tools/check_dist.py`, `CHANGELOG.md`.

**Do.**
1. **The user:** make a PyPI account (and one on TestPyPI), with 2FA.
   Then, on both, add a *pending publisher* (trusted publishing): owner
   `sigveka`, repository `hexmesh`, workflow `release.yml`, environment
   `pypi` (TestPyPI: `testpypi`).  No API token is made or stored.
   Tell the coding session when it's done.  If PyPI refuses the account
   again, say so here and stop: 1.0 ships with the wheel URL.
2. **The workflow:** after the existing build and check, a job that
   publishes the same files with `pypa/gh-action-pypi-publish`, by
   OIDC (`id-token: write`), in the `pypi` environment.  A manual run
   can target TestPyPI.  The release's assets and URL-install checks
   stay.
3. **A trial on TestPyPI** with a pre-release (`0.9.1rc1` or the next
   one due): publish, then `pip install -i https://test.pypi.org/simple/
   --extra-index-url https://pypi.org/simple/ hexmesh` in a fresh venv
   on Linux, and run `hexmesh doctor`.
4. **The pages**, only once a real release is on PyPI: *Get started*
   and *Install* lead with `pip install hexmesh`; the wheel URL and the
   git line stay as the other ways.  `RELEASING.md` gains the PyPI
   step and how to check it.  Decision 0042's note of the outcome goes
   under *Outcome* for design.

**Accept.**
- A release publishes to PyPI from the workflow, with no stored token.
- `pip install hexmesh` in a fresh venv installs that release, and
  `hexmesh doctor` runs.
- The README's first line is `pip install hexmesh`.

**Out of scope.**  conda-forge (1.x); a different package name.

## Agent notes

## Questions for design

## Outcome

**Not by 1.0** (2026-12-28, the user's choice, recorded before the
v1.0.0 tag as decision 0077 item 3 asks).  No PyPI account yet, so 1.0
ships with the wheel URL as 0.9.0 did; the README's install lines are
the wheel URL and git, unchanged.  The task stays open for 1.x, blocked
on step 1.
