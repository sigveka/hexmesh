# 0230 — The docs site: *On this page* marks the section being read

- **Status:** ready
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

## Questions for design

## Outcome
