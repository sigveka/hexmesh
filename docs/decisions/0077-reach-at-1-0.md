# 0077 — Reach at 1.0: how people find, install, try and ask about hexmesh

- **Status:** accepted (2026-12-13, the user: "I would like your
  suggestions implemented")
- **Date:** 2026-12-13
- **Tasks:** 0237, 0238, 0239, 0240, 0241, 0236 (part B)
- **Amends:** [0042](0042-road-to-1-0.md) (criterion 6, distribution
  without PyPI: PyPI is tried again); [0059](0059-after-1-0-roadmap.md)
  (theme A, reach: part of it moves before 1.0)
- **Relates to:** [0070](0070-docs-visual-first-reader-grouping.md) (the
  reader pages), [0065](0065-docs-site-visual-profile.md) (the site's
  look), [0044](0044-volunteer-runs.md) (volunteer runs)

## Context

The design session assessed, on 2026-12-13, what a newcomer meets before
and after the content.  The content is strong: the README's *Get
started*, the gallery, a guide in plain words, 15 validation cases and
*Why hexmesh*, which already compares hexmesh with snappyHexMesh, cfMesh,
blockMesh, ICEM and Pointwise.  The way in was weak:

- **Found:** the repository had no website link or social preview; a
  shared link showed a generic card.  GitHub's traffic for the 14 days
  to 2026-12-13: 209 views, 26 unique visitors, no issues opened by
  anyone but the maintainer.
- **Installed:** the first command is a 90-character wheel URL that
  changes with each release.  0042 ruled PyPI out only because an
  account couldn't be made on 2026-11-08.  The name `hexmesh` is free
  on PyPI (checked 2026-12-13).
- **Tried:** nothing runs without an install.
- **Asked:** Discussions are off; there are no issue templates or code
  of conduct.
- **Cited:** `CITATION.cff` has no DOI.
- **Heard of:** nothing announces it where its users are.

The same day the user set the website and the topics.

## Options

### A. Leave reach to 1.x (0059's theme A)
1.0 ships as it is.  The first users who'd find it would meet the same
barriers.

### B. The cheap and the high-value parts before 1.0 (chosen)
Fix finding, installing, trying and asking before the 1.0 tag, and
announce at the tag.  A paper and more channels wait.

### C. Everything, including a JOSS paper, before 1.0
A paper is weeks of writing and a review on someone else's schedule.

## Decision

**B.**

1. **Signals** (done or the user's): the website and topics (done,
   2026-12-13); a social preview image (the design session makes it;
   the user uploads it).
2. **Asking and reporting** (task 0237): issue forms for a bug and for
   "my network won't mesh", each asking for `hexmesh doctor` output and
   the spec or PCF file; a feature request; a chooser that sends
   questions to Discussions and points at the guide.  Discussions on,
   with *Q&A* and *Show and tell*.  A code of conduct adopted by
   reference (Contributor Covenant 2.1).
3. **PyPI, tried again** (task 0238).  The user makes the account.  If
   it works: releases publish by trusted publishing from the release
   workflow, and the README's first line becomes `pip install hexmesh`.
   If it doesn't by 1.0, 1.0 ships with the wheel URL as 0.9.0 does,
   and conda-forge stays 1.x.  No package under another name.
4. **A try-it notebook** (task 0239): one notebook that installs
   hexmesh, builds the insulated tee, prints the predicted and meshed
   cell counts and shows the mesh.  It opens in Google Colab from a
   badge in the README and the guide.  It is checked to run there before
   the badge goes up; Binder is the fallback.
5. **Pictures in dark mode** (task 0240): every picture our tools
   generate (gallery renders, case figures, plots) comes in a light and
   a dark version, chosen by the reader's colour scheme.  The
   hand-drawn sketches get transparent backgrounds.
6. **A DOI** (task 0236 part B): the user connects Zenodo to the
   repository before the 1.0 release.  Part B adds the DOI to
   `CITATION.cff` and the README.
7. **The announcement** (task 0241): the design session drafts posts
   for the CFD Online OpenFOAM meshing forum, r/CFD and LinkedIn, with
   the hero, three accepted cases and the volunteer programme.  The user
   posts them after the tag.
8. **After 1.0:** a JOSS paper (0059's theme A).

## Consequences

- **DESIGN.md:** none.
- **Decision 0042:** a note: PyPI is tried again (item 3); 1.0 doesn't
  wait on it.
- **Decision 0059:** a note under theme A.
- **Task 0236:** part B depends on 0237–0241, adds the DOI (item 6),
  and checks the README's install line against item 3's outcome.
- **The user does:** the social preview upload, Discussions on, the
  PyPI account, Zenodo, the posts.  Each is listed in its task.
- **Easier:** a newcomer can find hexmesh from a shared link, install
  it in one short line (if PyPI works), try it in a browser, and ask.
- **Harder:** issues and Discussions need answers.  A second
  distribution channel (PyPI) needs each release to publish there too,
  through the same workflow.
- **Future expansions:** none constrained.  A PyPI package suits the
  agent SDK (0019) and the simulation suite (0030), which other tools
  install.  Vascular networks (0018), flow restrictions (0021) and
  pipe-in-pipe (0035) are untouched.

## Verified vs. assumed

- **Checked:** the traffic numbers and repository settings (GitHub
  API); `pypi.org/pypi/hexmesh/json` returns 404; *Why hexmesh*'s
  comparison; `CITATION.cff` without a DOI; no community files in
  `.github/`.
- **Assumed:**
  - Zenodo's GitHub login avoids the email problem PyPI had (not
    tried);
  - gmsh's pip wheel runs on Colab (0239 checks it before the badge);
  - PyPI accepts an account now (0238 finds out).
