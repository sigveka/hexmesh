# 0224 — The docs site on Essens 0.1.6: one shared `assets/`, no faces, the full hero, print links

- **Status:** ready (after Essens 0.1.6 is released: `gh release list --repo Essens-lang/essens`)
- **Decision:** [0049](../decisions/0049-docs-site-from-markdown.md),
  [0065](../decisions/0065-docs-site-visual-profile.md)
- **Depends on:** an Essens 0.1.6 release.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  0.1.5's site has a copy of Essens's assets (about 1 MB, mostly
faces hexmesh doesn't use) beside every output folder.  The README's
`<picture>` hero shows only part of itself.  Printing a page writes
every relative link's target.  Essens built fixes for all three for
0.1.6 (`docs/integrations/essens.md`, the 2026-12-05 sections, *planned,
not verified*).  Tasks 0172 and 0216 proposed this follow-up.

**Where.**  `.github/workflows/docs.yml` (`ESSENS_VERSION`), `essens.yaml`
(`render.html.fonts`), `docs/site.py` (the version check, the asset
paths it rewrites), `docs/integrations/essens.md`.

**Do.**
1. **Read the release's notes** (Essens promised a "what breaks" list
   from 0.1.5 on) and its `essens describe`.  Compare `contracts` with
   0.1.5's.  Check each *planned, not verified* point in the integration
   note against the **release archive**, not a local build.  Mark each
   verified, or say what differs.
2. **Move the pin** to 0.1.6.  Set `render.html.fonts: none` (decision
   0065: system faces).
3. **One `assets/`:** the build writes one at the output's top.  Record
   the site's size before and after (0.1.5: about 72 MB), and the number
   of asset folders (expect 1).
4. **The hero:** remove task 0226's stopgap in `site.py` first, then check the README's four-source `<picture>` on the site: light
   and dark, animated, and still frames with reduced motion.  Check in a
   browser (forcing the schemes as task 0172 did).  Lint shows no
   `HtmlNotRead` for it.
5. **Print:** relative links no longer print their targets.  Check a
   print preview of a page with many links (the glossary or a
   validation sheet).
6. **Versions:** a source build reports `0.1.6+dev.<commit>` (Essens's
   plan).  If so, `site.py`'s version check can tell a local build from
   the release; make it say which it found.

**Accept.**
- The site builds on the 0.1.6 archive with every link resolved and no
  error diagnostics.  One `assets/`; the size recorded; the hero whole;
  print clean.
- The integration note's 0.1.6 points are verified or corrected.

**Out of scope.**  Mermaid (task 0219: hexmesh draws its own); other
Essens features.

## Agent notes

- **From task 0226 (2026-12-07):** `docs/site.py`'s `restore_hero` puts
  the README's `<picture>` back on 0.1.5.  With the pin at 0.1.6, delete
  it, its call in `main` (marked `# until Essens 0.1.6 (task 0224)`) and
  its two tests in `test_docs_site.py`, then check the hero as 0226 did.

## Questions for design

## Outcome
