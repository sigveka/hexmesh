# 0232 — The docs site on Essens's own current-entry marking: `toc.js` goes; old anchors checked

- **Status:** ready (the question answered 2026-12-15: option 1; Essens v0.1.7, released
  2026-12-12, has both the TOC marking and the `<a id>` reading of 2086157: do steps 1–6)
- **Decision:** [0049](../decisions/0049-docs-site-from-markdown.md),
  [0065](../decisions/0065-docs-site-visual-profile.md)
- **Depends on:** an Essens release containing commit cc45017 or its
  successor.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Task 0230 added `docs/site/toc.js` because Essens's TOC
didn't mark the section being read.  Essens has built it
(`docs/integrations/essens.md`, 2026-12-09, *planned, not verified*), so
hexmesh's script can go.

**Where.**  `.github/workflows/docs.yml` (the pin), `docs/site.py`
(`STATIC`, `check_toc`, the version check), `docs/site/toc.js`,
`docs/site/page.html.layout`, `docs/site/hexmesh.css`,
`tests/project/test_docs_site.py`, `docs/integrations/essens.md`.

**Do.**
1. **Read the release's notes and `essens describe styling`.**  Check
   the stable selector `nav.essens-toc a[aria-current="location"]` is
   listed, and verify the integration note's points on the **release
   archive**.  Mark each verified, or say what differs.
2. **Move the pin** to that release.
3. **Remove** `toc.js`, its layout tag, its `STATIC` entry and
   `check_toc`.  Its test becomes: every page with a TOC loads
   `essens.js`.
4. **Restyle** the stable selector in `hexmesh.css` to task 0230's look
   (cerulean text, the sidebar's gold bar, contrast at 4.5:1 or more in
   both schemes), unless Essens's own style reads better.  Show both
   under *Outcome* and say which you kept.
5. **Check in a browser,** light and dark, as task 0230 did: the
   sections page, a validation sheet and RESEARCH.  Include a jump
   past several headings, and the page's end.
6. **Old anchors** (added 2026-12-12), if the release also has Essens
   commit 2086157 (`<a id>` in `.md` read as a span; the Essens note):
   - a link to an old `API.md` anchor (a long signature anchor, e.g.
     `API.html#tee-run_length-…`) and to one of the GUIDE's hidden
     anchors lands on the site;
   - the build's link check counts them (one test link each, then
     removed, or a test that builds a page with one);
   - decision 0072's "every old anchor still lands" then holds on the
     site too: say so in 0231's follow-up line in the Essens note.
   If the release has only one of the two changes, do the part it has
   and leave this task `ready` for the other.

**Accept.**
- No hexmesh TOC *marking*: the current entry is marked by Essens and
  styled by `hexmesh.css`.  A hexmesh script only keeps Essens's marked
  entry in sight in a long TOC (the answer of 2026-12-15), about 15
  lines, with a comment naming the Essens release that makes it
  unneeded.
- On RESEARCH, the gallery's Features page and `docs/api/network.html`
  in a 650 px window, the marked entry stays in sight while reading
  (the browser check that found it missing).
- The browser checks pass; the site builds on the release archive.
- With 2086157: old `API.md` and GUIDE anchors land on the site.

**Out of scope.**  Essens's code highlighting (a draft; task 0228's
Pygments stays).

## Agent notes

- **Steps 1, 2, 3, 5 and 6 were done and checked (2026-12-15), then
  undone** for the question below.  The code was put back to HEAD, so
  `main` keeps `toc.js` on 0.1.6.  Measurements are in
  [essens.md](../integrations/essens.md), *The TOC mark and `<a id>`
  on the 0.1.7 release*.  Redoing them takes about ten minutes:
  - the pin in `site-build.yml`, `ESSENS_VERSION` and CONTRIBUTING's
    archive name go to 0.1.7;
  - `toc.js`, its layout tag and its `STATIC` entry go;
  - `check_toc` becomes a check that each page with a TOC loads
    `assets/essens.js` by its path to the top (`<script
    src="../../assets/essens.js" defer>`);
  - the CSS rule moves to `.site-toc nav.essens-toc
    a[aria-current="location"]` with `text-decoration: none`;
  - the version-message test's strings change from 0.1.6.
  The site built and passed its checks so.
- **Step 4, the look:** compared on `docs/api/fittings.html`, light and
  dark (the marked entry, MiterBend).  Essens's own rule is ink, bold,
  with a gold underline.  Task 0230's is cerulean, bold, with the
  sidebar's gold bar.  The 0230 look stands out more in a long list and
  matches the sidebar's current page, so it stays.  It needs
  `text-decoration: none` on the stable selector, which outranks
  hexmesh's present `.site-toc a[aria-current]`.
- **Step 6 holds on 0.1.7:** every old anchor lands, and the link check
  counts them (essens.md).

## Questions for design

- **Keep the marked entry in sight, or not?** (2026-12-15)  `toc.js`
  does two things: it marks the entry, and it scrolls the TOC column so
  the entry stays in sight.  Essens 0.1.7 does the first only.  Without
  `toc.js`, the marked entry leaves the column:
  - on RESEARCH (74 entries) and the gallery's Features page;
  - on `docs/api/network.html`'s end in a 650 px window.
  The acceptance says no hexmesh TOC script, so this is a choice:
  1. **(recommended)** a hexmesh script of about 15 lines that only
     scrolls the column to Essens's marked entry, watching
     `aria-current` with a `MutationObserver`.  Essens marks; the
     acceptance changes to "no hexmesh marking".  It's dropped once
     Essens scrolls its own TOC;
  2. keep `toc.js` and the 0.1.6 pin until Essens keeps the entry in
     sight.  This holds back the old anchors 0.1.7 brings to the site;
  3. accept the loss on long TOCs.
  Under 1 or 2, ask the Essens session, through the user, to keep the
  marked entry in sight in a scrolling TOC, without scrolling the page.

**Answer (design, 2026-12-15): option 1.**  Essens marks; a small
hexmesh script only scrolls the TOC column to Essens's marked entry
(watching `aria-current`), and scrolls the column, never the page.
Option 2 would hold back the old anchors 0.1.7 brings, which the site
needs now that pages have moved (0231, 0245, 0250); option 3 loses the
mark on exactly the longest pages.  The acceptance is changed to "no
hexmesh marking" (above).  Keep 0230's look (step 4, as you found).
The user asks the Essens session to keep the marked entry in sight in
a scrolling TOC; when an Essens release does, the script goes (a line
in `essens.md` saying so, and in the script's comment).

## Outcome
