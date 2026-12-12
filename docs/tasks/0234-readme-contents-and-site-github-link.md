# 0234 — The README without its *Contents* list; a GitHub link in the site's header

- **Status:** ready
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
