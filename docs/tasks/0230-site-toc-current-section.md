# 0230 — The docs site: *On this page* marks the section being read

- **Status:** done (2026-12-09)
- **Decision:** [0049](../decisions/0049-docs-site-from-markdown.md)
  (a short project script; no outside request),
  [0065](../decisions/0065-docs-site-visual-profile.md) (the palette).
  The user, 2026-12-09: "Could the 'On This Page' titles become
  highlighted as I scroll down", "yes, write it up".
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**
- *On this page* (Essens's `<nav id="essens-toc">`, placed in
  `<aside class="site-toc">` by the layout) doesn't show where the
  reader is.
- Essens's `essens.js` doesn't track scrolling, and `describe styling`
  names no current-entry selector (0.1.6+dev, checked 2026-12-09).
- CSS alone can't do it across browsers yet (`:target-current` is
  Chrome-only).

**Where.**  `docs/site/` (a new `toc.js`, `hexmesh.css`,
`page.html.layout`), `docs/site.py` (`STATIC`), the site's tests,
`docs/integrations/essens.md`.

**Do.**
1. **The script,** `docs/site/toc.js`, loaded with `defer`, about 30
   lines, no library:
   - an `IntersectionObserver` on the headings the TOC links to;
   - the current entry is the last heading above a line near the top of
     the viewport (below the sticky header), so the right entry holds
     while the reader is inside a long section;
   - set `aria-current="location"` on that link, and remove it from the
     others;
   - at the page's end, the last heading is current even if it never
     reaches the line;
   - keep the current entry in view inside a long TOC
     (`scrollIntoView({block: "nearest"})`), but only within the TOC,
     never scrolling the page.
     `behavior: "smooth"` only without `prefers-reduced-motion`;
   - no script: the TOC works as today.
2. **The style** in `hexmesh.css`: `.site-toc a[aria-current]` in the
   accent colour with a left bar, from the palette (`light-dark()`),
   with text at 4.5:1 on its ground in both schemes.
   - Also the phone layout (task 0223): it applies there too if the TOC
     shows; say how.
3. **No outside request** (task 0223's build check passes); the script
   is copied like the other static files.
4. **A test** on the built site: every page with a TOC loads
   `toc.js`, and the file exists.  A browser check by hand: scroll the
   sections page and a validation sheet, light and dark; screenshots
   under *Outcome*.
5. **Record** in `docs/integrations/essens.md` that Essens's TOC has no
   current-entry marking, and that hexmesh adds it.  Tell the Essens
   session (through the user), so this can go if Essens adds it.

**Accept.**
- Scrolling a long page moves the marked entry with the section in
  view; clicking an entry marks it; the page end marks the last entry.
- Light and dark at 4.5:1; reduced motion respected; no new request.

**Out of scope.**  The left sidebar's current page (already marked);
TOC depth.

## Agent notes

- **Step 1, a scroll listener instead of the `IntersectionObserver`.**
  The first version observed the headings with a band at the top 15 %
  of the viewport.  In Chrome a jump (scrolling straight to 20 % and
  90 % of RESEARCH) left the mark on the old section: every heading
  crossed the band between two frames, so none intersected and the
  observer never fired.  The script now listens to `scroll` and
  `resize` (passive), with one update a frame through
  `requestAnimationFrame`, and finds the last heading above the line.
- **Step 1, the TOC's own scroll** is `toc.scrollBy` by the entry's
  distance outside the aside's box, not `scrollIntoView`, which also
  scrolls the page.
- **Step 4, the test on the built site** is a build check:
  `site.check_toc` fails the build for a page with Essens's TOC that
  doesn't load `_static/toc.js` by its own path, or for a missing file.
  It runs with the link and outside-request checks.  Unit-tested on a
  planted site.

## Questions for design

## Outcome

**Done 2026-12-09.**

- **Files:**
  - `docs/site/toc.js` (40 lines);
  - `docs/site/hexmesh.css` (`.site-toc a[aria-current="location"]`);
  - `docs/site/page.html.layout` (`<script … defer>`);
  - `docs/site.py` (`STATIC`, `check_toc`, the build's message);
  - `tests/project/test_docs_site.py`, two tests:
    - the build check on a planted site;
    - the style's contrast and the script's rules: `aria-current`,
      reduced motion, passive, and never `scrollIntoView` or
      `window.scroll`;
  - `docs/integrations/essens.md`.
- **The style:** the accent `--c-cerulean`, bold, with the sidebar's
  gold bar, as the sidebar marks the current page.  5.94:1 on the page
  in light, 7.50:1 in dark.  Below 75rem the TOC is hidden, so phones
  have no TOC and nothing to mark.
- **Build:** 46.6 MB, links and anchors checked, no outside request;
  every page with a TOC loads the script.
- **Browser check** (headless Chrome, 1400 × 800, light and dark):
  - pages: `docs/guide/sections.html`, `validation/rect_duct/RESULTS.html`
    (24 entries) and `docs/RESEARCH.html` (142);
  - the marked entry follows the scroll in 10 % steps;
  - the page end marks the last entry;
  - a click marks its entry, also at the page end, where the clicked
    heading can't reach the line;
  - jumps to 20 %, 30 %, 60 %, 90 % and 100 % of RESEARCH end with the
    marked entry inside the TOC's box, with and without reduced motion,
    and the page doesn't move;
  - smooth scrolling (no reduced motion) takes under 1.8 s, and reduced
    motion is instant.
- **Screenshots** (the TOC column):
  - the sheet, light ([0230-sheet-light-mid.png](img/0230-sheet-light-mid.png))
    and dark ([0230-sheet-dark-mid.png](img/0230-sheet-dark-mid.png));
  - RESEARCH at 60 %, dark, the TOC scrolled to 7.16
    ([0230-research-dark-60.png](img/0230-research-dark-60.png)).
- **Not done:** telling the Essens session; the user is asked to.
