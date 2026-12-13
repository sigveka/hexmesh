# 0232 — The docs site on Essens's own current-entry marking: `toc.js` goes; old anchors checked

- **Status:** ready (Essens v0.1.7, released 2026-12-12, has both the TOC marking and the `<a id>` reading of 2086157: do steps 1–6)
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
- No hexmesh TOC script; the current entry is marked by Essens and
  styled by `hexmesh.css`.
- The browser checks pass; the site builds on the release archive.
- With 2086157: old `API.md` and GUIDE anchors land on the site.

**Out of scope.**  Essens's code highlighting (a draft; task 0228's
Pygments stays).

## Agent notes

## Questions for design

## Outcome
