# 0234 — The README without its *Contents* list; a GitHub link in the site's header

- **Status:** done (2026-12-13)
- **Decision:** [0070](../decisions/0070-docs-visual-first-reader-grouping.md)
  point 7 (the README as a front page);
  [0065](../decisions/0065-docs-site-visual-profile.md) (the site's
  header); task [0223](0223-site-local-badges-phone-nav.md) (no request
  leaves the site)
- **Depends on:** none.
- **Blocks:** none.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-12-12): the README's *Contents* section "is now
superfluous (considering we have pages)".
- On the site, the *On this page* column and the sidebar list the same
  headings.  On GitHub, the outline button above every README does.
- The list is kept by hand, about 15 lines before the first code, and
  goes stale when a heading changes.

The site has no visible link to the repository.  Its only link to GitHub
is the footer's "Rendered from README.md", which opens one file.

**Do.**
1. **Delete `## Contents`** from `README.md`, and the `---` rule after
   it if nothing else needs it.  Check that no page links
   `README.md#contents` (`grep -rn "#contents"`).
2. **A GitHub link in the site's header** (`docs/site/page.html.layout`):
   - at the header's right, on every page: the GitHub mark as inline SVG
     (`fill: currentColor`, `aria-hidden="true"`) and the word "GitHub";
   - its address from `REPO_URL` in `docs/site.py`, through a new
     `@@REPO@@` marker, so it's written in one place;
   - styled in `docs/site/hexmesh.css` with the header's ink and focus
     ring, in light and dark;
   - on phones (the 50 rem fold), the mark alone with an `aria-label`,
     so the header fits one line;
   - no file or request from another site (task 0223's build check
     still passes).
3. **The footer stays** ("Rendered from … at … by Essens"): it links the
   exact file at the exact commit.
4. **Tests** (`tests/project/test_docs_site.py`):
   - every built page's header has one link to `REPO_URL`;
   - `README.md` has no `## Contents`.
5. **Look at it:** build the site and screenshot the front page at
   desktop and phone width, light and dark.  Put the four pictures in
   *Outcome*, as file names in your scratchpad, not committed.

**Accept.**
- The README starts its sections at *Get started*, then the ten lines.
- Every site page's header links the repository.
- The tests pass.
- The screenshots show the header on one line at both widths.

## Agent notes

## Questions for design

## Outcome

Done by the design session on branch `design-0235`, with task 0235
(commits 3b6d9a6, 3124e94; landed 2026-12-13).
- `## Contents` deleted from `README.md`; no page links `#contents`.
- The header's GitHub link: inline SVG mark and "GitHub", its address
  from `REPO_URL` through `@@REPO@@`; the mark alone with an
  `aria-label` under the 50 rem fold.  The footer is unchanged.
- Tests in `tests/project/test_docs_site.py`: one `REPO_URL` link in
  every built page's header; no `## Contents` in the README.  The fast
  suite passes (the subsea pipeline's two example-meshing tests left to
  CI: over 10 min here).
- Screenshots (scratchpad, not committed): `front-1366-light.png`,
  `front-1366-dark.png`, `front-390-light.png`, `front-390-dark.png`.
  The header is one line at both widths, in both schemes.
- Seen in them, for a follow-up: in dark the hero's cross-section
  picture sits in a white box (no dark variant), and "80 °C" breaks
  between number and unit (wants a no-break space).
