# 0249 — The docs site before 1.0: link previews, one title, a 404 page, a sitemap, and search decided

- **Status:** ready (before 1.0)
- **Decision:** [0080](../decisions/0080-user-guide-before-1-0-promise-one-way-in.md)
  (sixth extension, 2026-12-14); [0049](../decisions/0049-docs-site-from-markdown.md)
  and [0065](../decisions/0065-docs-site-visual-profile.md) (the site);
  [0077](../decisions/0077-reach-at-1-0.md) (the posts link here)
- **Depends on:** none.  [0232](0232-essens-toc-marking.md) moves the
  site to Essens v0.1.7: if it lands first, build on it; check its
  release notes for search and meta tags before writing your own.
- **Blocks:** [0236](0236-releases-0-9-and-1-0.md) part B.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The design session's review of the live site (2026-12-14,
decision 0080's sixth extension) found it clean and readable at desktop
and phone width, with the sidebar grouped by reader and the project
records folded.  But it has no search; no page description or link
preview tags, so a link shared in the 1.0 posts shows a bare title;
the home page's title is "hexmesh · hexmesh"; a wrong address gets
GitHub's generic 404 with no way back; and there is no sitemap.

**Where.**  `docs/site.py` (the layout's markers, the page list, the
build), the layout template it fills, `.github/workflows/site-build.yml`
(only if a new file must be deployed), `docs/integrations/essens.md`,
`README.md` (the features table's header), `tests/project/test_docs_site.py`.

**Do.**
1. **Link previews.**  Each page gets
   - `<meta name="description">`: the page's first paragraph's first
     sentence, plain text, at most about 160 characters (or a
     front-matter line where a page has one);
   - Open Graph and Twitter tags: `og:title`, `og:description`,
     `og:url` (the page's absolute URL), `og:type`, `og:image` and
     `twitter:card` (`summary_large_image`).  The image is the social
     preview: build it with `docs/gallery/build.py --social` (task
     0193) into the site's assets at build time, or commit a copy if
     the build can't make it (it's about 1280×640; say which under
     *Agent notes*).
   - A test checks every page has a non-empty description and the
     `og:` tags, and the image exists in the built site.
2. **One title.**  The home page's `<title>` is `hexmesh`; other pages
   stay `<page> · hexmesh`.  A test.
3. **A 404 page** in the site's layout: "This page isn't here" (it may
   have moved: the API reference was split, and the validation pages
   are splitting in 0245), with links to Home, the user guide, the API
   reference and the gallery.  GitHub Pages serves a top-level
   `404.html`; check it is deployed and served (fetch a wrong address
   after the deploy and look).
4. **A sitemap and robots.**  `sitemap.xml` listing every reader page
   (not the records: decisions, tasks, integrations), with absolute
   URLs; `robots.txt` naming it.  Absolute URLs come from one base URL
   constant in `site.py` (the README's site link).
5. **Search: decide, then build if small.**
   - Read Essens's docs and release notes (v0.1.7 and newer) for
     search, and record the answer, with the version and date, in
     `docs/integrations/essens.md`.
   - If Essens has it, switch it on.
   - If not: a client-side search built at site-build time: an index
     of every reader page's title, headings and the API's entry names
     (not the records), a box in the header, results as links, no
     outside requests (0223's rule), working without a server.  Keep
     the index small (say under 300 kB) and say what it came to.
   - If neither is small (more than about a day), stop and write under
     *Questions for design* with what you found; design then moves it
     to 1.x.
6. **The README's features table:** the empty header row (`| | |`)
   renders as a bare grey bar.  Give it real headers, or make it a
   list, keeping the hand-written `readme:features` block's rule (its
   comment in `build.py`).
7. **Link texts that are file names** on reader pages: "API.md",
   "validation/README", "CONTRIBUTING", "README" where the target is a
   page, say what it is ("the API reference", "running the validation
   cases").  Search the reader pages (README, `docs/GUIDE.md`,
   `docs/guide/`, gallery, validation front pages); not the records.
   Mermaid node labels count too (`validation/README` in the guide's
   diagram, if 0243 kept one).
8. CHANGELOG *Unreleased* (Docs): one line.

**Out of scope (1.x).**  The sidebar's size (every page carries all
427 entries, about 100 kB, mostly the folded records): an Essens
question, or an index page for the records.

**Accept.**
- Every reader page has a description and link-preview tags; the
  preview image is served (a test on the built site, and one link
  pasted into a preview checker by hand, noted under *Outcome*).
- The home page's title is `hexmesh`.
- A wrong address on the live site shows the site's own 404 page with
  links back (checked after the deploy).
- `sitemap.xml` and `robots.txt` are served; the sitemap lists reader
  pages only.
- Search: either working on the site, or recorded as decided against
  for 1.0 with the reason, under *Questions for design*.
- No bare grey header on the README's feature table; no file name as
  link text on the reader pages listed.
- The docs tests pass; the site builds and deploys.

## Agent notes

## Questions for design

## Outcome
