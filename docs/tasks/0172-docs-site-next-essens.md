# 0172 — The docs site on the next Essens release: layouts, MathML, no KaTeX

- **Status:** done (2026-12-05); the docs workflow's first run is 0137's
- **Decision:** [0049](../decisions/0049-docs-site-from-markdown.md)
  (the site from the Markdown); [0065](../decisions/0065-docs-site-visual-profile.md)
  (the visual profile, replacing 0049 item 5)
- **Depends on:** Essens v0.1.5 (released 2026-12-05,
  `gh release list --repo Essens-lang/essens`): pin it.  Test against the
  release archive, not `~/.local/bin/essens`, which was not yet updated.
- **Blocks:** 1.0 (decision 0042 note 2026-11-28; the user: "Doc site will be updated").

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  `essens describe` on the local build (2026-11-17,
`docs/integrations/essens.md`, the section "The local build after
0.1.4") shows changes that break or obsolete parts of the site build:
- `--template` is refused for `--layout`, so `python3 docs/site.py`
  fails with the local build today;
- HTML math is MathML with no script, which leaves the vendored KaTeX
  unused;
- `--linked` replaces `--pictures linked`, and each page carries
  Essens's own stylesheet;
- `folder-pages` works, fixing v0.1.4's duplicate-id lint failure.
CI pins v0.1.4, so nothing is broken there yet.  The next release
carries these changes.

**Do.**
1. **Now:** CONTRIBUTING's *The docs site* says which Essens builds the
   site: the v0.1.4 release archive (the link and the pin in
   `.github/workflows/docs.yml`), not a newer source build, until this
   task's step 2 lands.  `docs/site.py` checks the version where it can.
   Since a source build also says `0.1.4`, it catches the
   `--template is now --layout` error and exits with a message naming
   the archive, not Essens's raw error.
2. **When the release is out:** read its `essens describe`.  Compare
   `contracts` with the 2026-11-17 values (all 1.0) and re-check the
   integration note's points against the release archive itself, not a
   local build (the lesson of 0137's `folder-pages`).
3. **Layout:** `docs/site/page.html.tmpl` becomes a layout
   (`layouts/site/html.layout` or a file path in `essens.yaml`'s
   `render.html.layout`).  Its `&[textus]` and `&[toc]` stay, and the
   `@@…@@` text `docs/site.py` fills stays.  Then `site.py` drops
   `--template`.
4. **Math:** render RESEARCH and the other pages with equations and
   count `MathNotConverted`.  Fix each equation in the Markdown so that
   it still reads on GitHub, or list it under *Agent notes* if it can't
   be.  Then remove `docs/site/vendor/katex/` and the template's KaTeX
   lines.  Record the size saved.
5. **Styles: decision 0065's profile** (changed 2026-12-05 by the
   design session; the choice this step left open is made):
   - Essens's stylesheet and script stay (`&[preamble]` in the
     layout).  `docs/site/hexmesh.css` and `docs/site/oh-mark.svg` are
     new; the layout links them with `@@ROOT@@` and uses the mark as
     header logo and favicon.  `site.css`, simple.css and
     `docs/site/vendor/` go, and `site.py` copies the two new files to
     `_static/`;
   - start from the design session's draft under *Agent notes*, which
     was previewed on the whole site;
   - a test checks every text colour against its grounds at 4.5:1, in
     light and dark, with the text–ground list copied from `essens
     describe styling` and the `describe` contract version it came from;
   - use `--linked` / `render.html.assets: linked` in place of
     `pictures: linked`.  Record the site's size, and how many asset
     folders it writes (30 on the 2026-12-05 local build: one per output
     folder, about 1 MB each).  If the release shares one copy, use that.
6. **`folder-pages`:** confirm that lint passes on all `README.md` and
   `RESULTS.md` pages with the release.  If the docs workflow ran by hand
   only because of that failure or the private repository, say which
   still holds.
7. **Move the pin** (`ESSENS_VERSION` in the docs workflow), rebuild,
   and compare with the v0.1.4 site: page count, broken links (0), and
   a look at RESEARCH, the GUIDE and a validation page in light, dark,
   phone width and print preview (decision 0065).  The README hero is a
   static PNG on the site until Essens keeps `<picture>` (decision 0065
   item 6): check whether the release does.  Update
   `docs/integrations/essens.md` (the new release's verified behaviour;
   the local-build section becomes history) and CONTRIBUTING.

**Accept.**
- Step 1: CONTRIBUTING names the archive; `site.py` gives a clear
  message with a newer build.
- Steps 2–7: the site builds with the new release, with no KaTeX, no
  `--template` and no error-level diagnostics; every link resolves;
  `MathNotConverted` is 0, or each one is listed; the pin is moved; the
  integration note matches the release.

**Out of scope.**  Changes to the look beyond decision 0065; patching
Essens's output (e.g. restoring `<picture>`); making the docs workflow run on
every push (it depends on Essens's repository being public).

## Agent notes

- **2026-12-05, from the Essens session:** v0.1.5 is released, with the
  layouts, MathML and the styling contract this task needs.  The
  `<picture>` fix and one relative `assets/` at the output root
  (decision 0065 item 6 and *Consequences*) are planned for 0.1.6.  Ship
  on 0.1.5 with the static hero and the per-folder assets; a follow-up
  moves the pin to 0.1.6 and checks both.

- **The design session's draft of decision 0065's profile** (2026-12-05).
  It was built on the whole site with the local Essens build: `site.py`
  patched to `--layout <this layout> --linked`, in the session's
  scratchpad, deleted after.  The layout is `page.html.tmpl` with the
  three KaTeX lines and simple.css's link replaced by `&[preamble]`,
  the favicon `<link>`, `<link rel="stylesheet"
  href="@@ROOT@@_static/hexmesh.css">`, and `<img
  src="@@ROOT@@_static/oh-mark.svg" alt="" width="28" height="28">`
  inside `.site-title`.  Fixes found on the preview are in the CSS:
  - Essens's `article` sets its own width, overridden;
  - the hover `§` is moved into the margin;
  - the header stays dark in both schemes;
  - the title colour beats `a:visited`;
  - thin scrollbars on the sidebars.
  The palette's contrast was computed (worst 5.3:1); turn that into
  step 5's test.

  `docs/site/hexmesh.css` (draft):

  ```css
  /* hexmesh's visual profile on Essens's stylesheet (draft, decision 0065).
     Colours: hexmesh's materials as rendered in the gallery: fluid blue for
     structure (links), steel orange for marks (rules), insulation green for
     continuity.  Grounds: the hero image's own (white; #0D1117 in the dark),
     so it sits on the page without a seam.  Every text colour is at least
     4.5:1 on its grounds (Essens's styling contract; palette.py checks). */
  :root {
    --c-parchment:       light-dark(#FFFFFF, #0D1117);
    --c-frame:           light-dark(#EEF2F6, #010409);
    --c-parchment-dark:  light-dark(#DDE3EA, #30363D);
    --c-code-ground:     light-dark(#F3F6F9, #161B22);
    --c-ink:             light-dark(#1B2330, #E6EDF3);
    --c-basalt:          light-dark(#2B3440, #C9D1D9);
    --c-basalt-shade:    light-dark(#1F2730, #DCE3EA);
    --c-basalt-tint:     light-dark(#EDF1F5, #1A2029);
    --c-cerulean:        light-dark(#1F63B8, #6CA6EE);
    --c-cerulean-shade:  light-dark(#174C8F, #9CC4F4);
    --c-cerulean-tint:   light-dark(#E3EEFB, #15243A);
    --c-gold:            light-dark(#D9822B, #E0913F);
    --c-gold-text:       light-dark(#9A5410, #EBA866);
    --c-gold-tint:       light-dark(#FBEBDA, #2E2114);
    --c-verdigris:       light-dark(#4E9A65, #5AA469);
    --c-verdigris-text:  light-dark(#2D6A41, #86C796);
    --c-verdigris-tint:  light-dark(#E2F1E6, #15261B);
    --c-sienna:          light-dark(#B3202A, #F08A8F);
    --c-sienna-tint:     light-dark(#F8E1E2, #33191B);
    --c-violet:          light-dark(#6A45B0, #B79CF0);
    --c-violet-tint:     light-dark(#ECE5F8, #231C36);
    --c-comment-lt:      light-dark(#5B6675, #8B96A3);
    /* Essens's ink-ground variants (code on a dark slab), kept near the ones above */
    --c-cerulean-dk:  #6CA6EE;
    --c-verdigris-dk: #5AA469;
    --c-sienna-dk:    #F08A8F;
    --c-violet-dk:    #B79CF0;
    --c-basalt-dk:    #C9D1D9;

    /* the reader's system faces: nothing downloaded, the look of the
       Markdown on GitHub, where most readers meet hexmesh first */
    --font-display: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    --font-body:    -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans", Helvetica, Arial, sans-serif;
    --font-mono:    ui-monospace, SFMono-Regular, "SF Mono", Menlo, Consolas, "Liberation Mono", monospace;
    --line-height: 1.6;
    --radius-md: 6px;
    --radius-sm: 4px;
  }

  /* headings: sans, firm, no display flourish; h1's rule is the steel wall */
  h1, h2, h3 { font-weight: 650; letter-spacing: -0.01em; }
  h1 { border-bottom: 3px solid var(--c-gold); padding-bottom: 0.3rem; }
  h2 { border-bottom: 1px solid var(--c-parchment-dark); padding-bottom: 0.2rem; }

  /* ---- the site's frame: header, sidebar, page, contents ---- */
  body { background: var(--c-parchment); }
  .site-header {
    display: flex; align-items: center; gap: 1rem; flex-wrap: wrap;
    padding: 0.55rem 1.25rem;
    /* dark in both schemes: the hero's dark ground, a band the logo sits on */
    --header-ground: light-dark(#1B2330, #161B22);
    --header-text: #E6EDF3;
    background: var(--header-ground); color: var(--header-text);
    /* a structured grid, faintly: hexmesh's cells */
    background-image:
      linear-gradient(to right, rgb(230 237 243 / 7%) 1px, transparent 1px),
      linear-gradient(to bottom, rgb(230 237 243 / 7%) 1px, transparent 1px);
    background-size: 18px 18px;
    border-bottom: 3px solid var(--c-gold);
  }
  .site-title {
    display: inline-flex; align-items: center; gap: 0.55rem;
    font-family: var(--font-display); font-weight: 700; font-size: 1.3rem;
    color: var(--header-text); text-decoration: none;
  }
  .site-title img { background: #FFFFFF; border-radius: 50%; padding: 1px; }
  .site-tag { color: #AEB8C4; font-size: 0.9rem; }

  .site-body {
    display: grid; grid-template-columns: 16rem minmax(0, 1fr) 14rem;
    gap: 2rem; max-width: 92rem; margin: 0 auto; padding: 0 1.25rem;
  }
  .site-main { min-width: 0; padding-bottom: 3rem; }
  /* Essens's article is a sheet of paper; on the site it is the page itself */
  .site-main > article {
    --paper-width: 100%;
    --paper-padding: 1.5rem 0 0;
    max-width: 52rem; margin: 0; border-top: none; background: none;
  }

  .site-nav, .site-toc {
    position: sticky; top: 0; align-self: start; max-height: 100vh; overflow-y: auto;
    padding: 1.25rem 0; font-size: 0.9rem; line-height: 1.45;
  }
  .site-nav { border-right: 1px solid var(--c-parchment-dark); padding-right: 1rem; }
  .site-nav ul, .site-toc ol { list-style: none; padding-left: 0; margin: 0; }
  .site-nav ul ul, .site-toc ol ol { padding-left: 0.9rem; }
  .site-nav li, .site-toc li { margin: 0.15rem 0; }
  .site-nav a, .site-toc a { text-decoration: none; color: var(--c-basalt); }
  .site-nav a:hover, .site-toc a:hover { color: var(--c-cerulean); text-decoration: underline; }
  .site-nav a[aria-current="page"] {
    font-weight: 650; color: var(--c-cerulean);
    border-left: 3px solid var(--c-gold); margin-left: -0.6rem; padding-left: calc(0.6rem - 3px);
  }
  .site-nav details { margin: 0.4rem 0; }
  .site-nav summary { cursor: pointer; color: var(--c-comment-lt); font-weight: 600; }
  .site-toc { overflow-wrap: anywhere; }
  .site-toc::before {
    content: "On this page"; display: block; font-weight: 650; margin-bottom: 0.4rem;
    color: var(--c-ink); font-size: 0.8rem; text-transform: uppercase; letter-spacing: 0.05em;
  }
  .site-toc nav.essens-toc { margin: 0; padding: 0; border: none; background: none; }

  /* wide content scrolls inside the page, never the page itself */
  .site-main table { display: block; overflow-x: auto; max-width: 100%; }
  .site-main pre { overflow-x: auto; }
  .site-main img { max-width: 100%; height: auto; }
  .math-display { overflow-x: auto; overflow-y: hidden; }

  .site-footer {
    margin-top: 3rem; padding-top: 1rem; border-top: 1px solid var(--c-parchment-dark);
    color: var(--c-comment-lt); font-size: 0.85rem;
  }

  @media (max-width: 75rem) {
    .site-body { grid-template-columns: 14rem minmax(0, 1fr); }
    .site-toc { display: none; }
  }
  @media (max-width: 50rem) {
    .site-body { display: block; padding: 0 1rem; }
    .site-nav { position: static; max-height: none; border-right: none;
                border-bottom: 1px solid var(--c-parchment-dark); }
    .site-nav > ul { display: flex; flex-wrap: wrap; gap: 0.1rem 1rem; }
    .site-nav > details { display: inline-block; margin: 0.2rem 1rem 0.2rem 0; }
    .site-nav > details[open] { display: block; }
  }
  @media print {
    .site-header, .site-nav, .site-toc, .site-footer { display: none; }
    .site-body { display: block; padding: 0; }
    .site-main table { display: table; overflow: visible; }
  }

  /* Essens's hover § before a heading hangs in the margin, so headings align with the text */
  .site-main :is(h1, h2, h3, h4, h5, h6)[id] { position: relative; }
  .site-main :is(h1, h2, h3, h4, h5, h6)[id]::before { position: absolute; right: 100%; padding-right: 0.3em; }
  .site-title, .site-title:visited, .site-title:hover { color: var(--header-text); }
  .site-nav, .site-toc { scrollbar-width: thin; scrollbar-color: var(--c-parchment-dark) transparent; }
  ```

  `docs/site/oh-mark.svg` (draft):

  ```xml
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" fill="none" stroke-linecap="round">
    <!-- the O-H cross-section: an O-grid ring around an H core, hexmesh's own topology -->
    <circle cx="50" cy="50" r="45" stroke="#1F63B8" stroke-width="7"/>
    <rect x="31" y="31" width="38" height="38" stroke="#D9822B" stroke-width="5"/>
    <path d="M31 31 18.2 18.2M69 31 81.8 18.2M31 69 18.2 81.8M69 69 81.8 81.8" stroke="#4E9A65" stroke-width="5"/>
    <path d="M50 31V69M31 50H69" stroke="#D9822B" stroke-width="3"/>
  </svg>
  ```

- **2026-12-05, coding session: step 1 folded into step 7.**  Step 1 (name
  the v0.1.4 archive) wasn't done before v0.1.5 came out, so CONTRIBUTING
  names the v0.1.5 archive.  `site.py`'s version check gives the message
  step 1 asked for: an `essens` reporting less than 0.1.5 (a source build
  says 0.1.4) stops with one naming the archive and CONTRIBUTING.
- **The layout is a path in `essens.yaml`** (`render.html.layout`), not
  `layouts/site/html.layout`.  `git mv` keeps its history from
  `page.html.tmpl`.

## Questions for design

## Outcome

**Files.**
- New: `docs/site/hexmesh.css` and `docs/site/oh-mark.svg` (the design
  session's drafts as they were, but for the CSS's header comment), and
  `tests/project/test_docs_site.py` (16 tests).
- `docs/site/page.html.tmpl` became `page.html.layout`: `&[preamble]`,
  the favicon, the profile's link and the mark in place of simple.css and
  KaTeX.
- `essens.yaml`: `render.html.layout` and `assets: linked`.
- `docs/site.py`: no `--template`; it copies `STATIC` to `_static/` and
  checks the version (`ESSENS_VERSION = (0, 1, 5)`, `need_version`).
- `.github/workflows/docs.yml`: pinned to `0.1.5`.
- Removed: `docs/site/site.css` and `docs/site/vendor/` (simple.css,
  KaTeX), 577 kB.
- Docs: CONTRIBUTING (the archive, the layout and profile, the test),
  `docs/integrations/essens.md` (a 0.1.5 section; the local-build sections
  marked as history), CHANGELOG.

**Tests:** the new file's 16 pass.  The fast suite, without the `.msh`
round trips, was stopped for low memory at 99 %: 4633 passed, 0 failed.
CI runs it all.

**Measured** on the v0.1.5 release archive (details in the integration
note):
- 359 pages in 65 s; every relative link and anchor resolves; lint gives
  6 `HtmlNotRead` warnings and no error.
- `MathNotConverted`: 0, over 293 equations on 14 pages (RESEARCH: 209).
  No Markdown needed changing.
- Site 71.7 MB, with 30 `assets/` folders: Essens's files are 1 MB a
  copy, 29.7 MB in all; pictures are 19.4 MB.  The November v0.1.4 site
  was 29.8 MB for 237 pages.  v0.1.4 can't build today's docs at all:
  its lint fails on the first duplicate `README` id.
- Contrast: worst 5.30:1, `--c-gold-text` on `--c-code-ground` in light
  (then `--c-sienna` on `--c-sienna-tint`, 5.34).
- `contracts`: the same as the 2026-12-05 local build (describe 2.0).

**Looked at:** RESEARCH, the GUIDE, the home page and the stenosis page:
- light and dark at 1400 px, and phone width at 420 px, in headless
  Firefox (dark forced with `:root { color-scheme: dark }`, as the design
  session did);
- print, RESEARCH and stenosis as PDF in headless Chromium.
All read as the preview did.  The hero is the static PNG: 0.1.5 still
drops `<picture>`.

**Step 6:** lint passes on every `README.md` and `RESULTS.md`.  The
workflow ran by hand only for two reasons.  The `folder-pages` failure
is gone.  The private Essens repository still holds: the runner reads
the release through the `ESSENS_TOKEN` secret.

**Seen, not changed (proposed follow-ups):**
- **The phone nav:** on a page of a big group, the open group (41
  validation pages) fills the first screen above the article.  Folding it
  at phone width, or a "Contents" link to jump past it, would fix it.
- **Printed relative links:** Essens prints `(../GLOSSARY.html#gate)`
  after each link.  The profile could hide relative targets in print
  (`a[href^="."]::after`), if design wants it.
- **Essens 0.1.6:** one shared `assets/` and `<picture>`.  A follow-up
  moves the pin and checks both (this task's *Agent notes*).
- **Triggers:** 0137's design answer adds push and pull-request triggers
  after the release; 0172's *Out of scope* keeps them off while Essens's
  repository is private.  With `ESSENS_TOKEN` set, they could run now;
  which holds is for design.
