# Essens

Version-specific behaviour of Essens (the `.ess` document tool) as it
concerns hexmesh's docs.  **Role:** it renders the docs site from the
Markdown (decision 0049, task 0137): `docs/site.py`, `essens.yaml`,
`docs/site/`.

## Open questions for the Essens session

None open.  The seven questions of 2026-12-15 were answered on
2026-12-22: see the last section, *Seven questions answered*.

## Essens 0.1.4 (2026-11-10)

**One history in a git repository: git's.**  Answered by the Essens
session (essens-ca), checked against its `docs/GIT-HISTORY.ess` and in a
temporary git repository (the files under `.git` unchanged before and
after `init`, `lint`, `log`, `commit`).
- A document's versions (v1, v2, …) are the commits on the default
  branch's first-parent line that change it (§2 `gh-version`).  A plain
  `git commit` makes one; `essens commit` never runs for it.
- Essens never writes the index, refs, tags or `.git` (§1 `gh-owners`).
  - `essens commit` writes nothing: it lints and prints "commit with
    git".
  - `essens milestone` and `baseline` print a `git tag -a
    essens/<doc>/<name> …` command for a person to run (§4).
  - `sign`, `accept` and `reject` write record files in the working tree
    (`essens/signatures/`, `essens/decisions/`), committed with git (§5).
  - `sync` refuses in a person's repository.
- A version is whatever git holds, half-staged hunks included; a
  "published" point is a milestone tag.  Version numbers change if
  history is rewritten: pin a milestone or a content id, not `@v3`.
- **Render-only works without `init`:** `--scratch` (in-memory, writes
  nothing) is the default outside a project.  `init` is only for history
  features (log, blame, show, milestones, version pins).
- **If `init` is run:** it does not edit `.gitignore` (hexmesh's already
  lists `.essens/`, line 23); it writes `AGENTS.md` unless one exists
  (hexmesh has none: it would create one, beside `CLAUDE.md`).
- **CI:** a shallow clone sees only fetched versions; use
  `fetch-depth: 0` for versions and milestone tags.

**Rendering, measured in a scratch project** (two documents, hexmesh's
`references.bib`; lint and render with `--scratch`, 0 diagnostics):
- Citations from `references.bib` render in CSL (chicago-author-date by
  default), with a reference list and DOI links.  One spacing glitch:
  "11 : 1358601" (volume : article number).
- A cross-reference renders with its type: write `[[eq-width]]`, not
  `Equation [[eq-width]]` (that gives "Equation Equation 1").
- HTML loads KaTeX from jsDelivr at `katex@0.16` (a floating minor);
  pages need the network for math.  The default page has no stylesheet.
- Pictures are inlined by default (a one-image page was 666 KB);
  `render.html.pictures: linked` writes them to `assets/`.
- No Markdown output: formats are html, html-fragment, jsonld, latex,
  pdf, revealjs, beamer.

**Rendering hexmesh's own Markdown as a site** (the user's idea,
2026-11-10: Markdown stays the source, Essens renders pages, as MkDocs or
Jekyll would).  A scratch copy of all 233 tracked `.md` files outside
`hexmesh/` and `tests/`, with their images and `references.bib`:
`essens render --scratch --to html --pictures linked --output-dir site/ <files>`.
- 233 pages in 15 s (156 MB peak), 21 MB with `assets/`.  Every `.md`
  link became a page link; all 883 relative links and image paths and
  every anchor resolve (GitHub-style slugs match), except links to
  files that aren't docs (LICENSE, CITATION.cff, `case.json`,
  `references.bib`).  RESEARCH: 189 inline and 14 display equations.
- **Same-named files** (`validation/*/RESULTS.md`) clash as one document
  id.  `folder-pages: [RESULTS]` in `essens.yaml` names each by its
  folder (checked); `[RESULTS.md]`, the form the 0.1.4 hint suggests,
  didn't match in the first 0.1.4 build.  The build installed
  2026-11-10 23:43 (still `0.1.4`) matches both forms (checked), and
  has the history wording in `--help` and `essens explain CODE`.
- **A `.md` file is read with Essens's syntax** (decided by Essens):
  `[[...]]` in prose is a reference; quote it in a code span.
- `HtmlNotRead` flags `<placeholder>` text that GitHub silently strips:
  it found three in hexmesh's docs.
- **No site navigation or theme:** Essens renders and checks pages;
  ordering, indexes and the site template are the project's own script
  after render (`--fragment` into a generator, or full pages), by its
  design ("The site is the project's", docs/CODE-PROJECTS.ess).  Whether
  Essens ships a site template is an open question there.

## The docs site's build (task 0137, 2026-11-11)

*History: the site moved to Essens 0.1.5 on 2026-12-05 (task 0172, below).
simple.css, KaTeX and `--template` are gone.*

**Pinned and vendored:**
- Essens **0.1.4** (the build installed 2026-11-10 23:43); the CI pin
  is in `.github/workflows/docs.yml`: the release archive
  `essens-v0.1.4-linux-x64.tar.gz` from
  `github.com/Essens-lang/essens/releases` (the `essens` and
  `essens-lsp` binaries at its root; a `.deb` too), per the Essens
  session 2026-11-11.  **The repository is private:** a runner needs an
  `ESSENS_TOKEN` secret or the repository made public (the Essens
  user's decision, asked), so the workflow runs by hand only until then.
- **simple.css 2.3.1** (MIT, Kev Quirk), `docs/site/vendor/simple.css/`:
  classless, no external requests (no `url()` or `@import`), light and
  dark from `prefers-color-scheme`.  Chosen over Pico's classless build
  for size (8.7 kB) and because its variables (`--bg`, `--accent`,
  `--border`, …) were enough for the layout in `site.css`.
- **KaTeX 0.16.11** (MIT, Khan Academy), `docs/site/vendor/katex/`:
  `katex.min.css`, `katex.min.js`, `contrib/auto-render.min.js` and the
  20 `.woff2` fonts only (browsers take woff2 first, so the woff/ttf
  fallbacks the CSS lists are never fetched).  Downloaded from jsDelivr,
  2026-11-11.

**Verified behaviour (0.1.4):**
- **`--template FILE` replaces the whole page**, `<head>` included:
  `&[textus]` is the article, `&[toc]` a `<nav class="essens-toc">`.  So
  the CDN KaTeX links Essens's default page carries are gone without
  post-processing; our template loads the local copy with the same
  auto-render delimiters (`\( \)`, `\[ \]`; Essens wraps them in
  `span.math-inline` / `.math-display`).  Text that isn't a slot
  (`@@TITLE@@`, …) passes through, which `docs/site.py` fills per page.
- **`render.html.template` in `essens.yaml` is read as a name only:**
  `docs/site/page.html.tmpl` and `./docs/site/page.html.tmpl` both give
  `named template … not found [NotFound]`, while the same path works as
  `--template`.  `--help` says a value with a separator or extension is
  a path.  Reported to the Essens session 2026-11-11: a confirmed bug,
  fixed after 0.1.4 (a path is read from `essens.yaml`'s folder and must
  stay inside the project).  `docs/site.py` passes `--template` until the
  pinned release has the fix.
- **The local `essens` isn't the pinned release** (2026-11-11): the
  Essens session reinstalled `~/.local/bin/essens` from its current
  source, with the yaml template fix and `--format json` on more
  commands, and it **still reports `0.1.4`**.  So `essens --version`
  doesn't tell a local build from CI's v0.1.4 archive.  `docs/site.py`
  uses only what v0.1.4 has (`--template`, `lint --format json`), so
  both build the same; check a new feature against the release archive
  before relying on it.
- **The v0.1.4 release has no `folder-pages`** (checked 2026-11-11 with
  the release archive itself, after the first CI run failed): two
  same-named files fail lint with "duplicate document id 'RESULTS' …
  Rename one file or set a unique 'id:' in the front matter", whatever
  `essens.yaml` says.  hexmesh has 21 `README.md` and 13 `RESULTS.md`.
  The local builds since 2026-11-10 have the feature, so the earlier
  note that "0.1.4" matched `folder-pages` was about a local build, not
  the release.  CI needs a later release (asked of the Essens session).
- **`essens lint --format json` writes one JSON array**, pretty-printed
  over many lines (not one object per line).
- **Diagnostics on hexmesh's docs** after task 0137's fixes: one
  warning, `HtmlNotRead` for README's `<sub>` (its text is kept).  Not an
  error, so the build passes.
- 237 pages in about 17 s; 29.8 MB with `assets/` and `_static/`.


## The local build after 0.1.4 (2026-11-17), from `essens describe`

*History: the 0.1.5 release carries these changes; its own behaviour is
in the last section.*

`essens describe` prints Essens's integration surface as JSON. Its
`contracts` key gives each promise to other programs a version of its
own (bindings, codes, command JSON, describe, editor, mcp, schemas: all
1.0 on 2026-11-17).  Re-run it after an Essens upgrade, compare
`contracts`, and check the points below.  It is the first place to look
before the vendor docs.

The **release** is still v0.1.4 (2026-11-06; `gh release list --repo
Essens-lang/essens`, checked 2026-11-17), which CI pins.  The **local**
`~/.local/bin/essens` (built 2026-11-17, still reporting `0.1.4`)
differs from it.  These differences break or obsolete parts of
hexmesh's site build once a release carries them:
- **`--template` is refused:** `essens: error: render: --template is now
  --layout (LAYOUTS.ess) [BadArguments]` (checked with a one-line
  page).  `render.html.template` is refused the same way.  A layout is
  a name (`layouts/NAME/html.layout`) or a file path, and its slots are
  the same `&[textus]` and `&[toc]`.  **`docs/site.py` passes
  `--template`, so `python3 docs/site.py` fails with the local build.**
  The v0.1.4 archive CI uses still takes `--template`.
- **HTML math is MathML,** "typeset by the browser with no script", in
  `span.math-inline` / `div.math-display`.  Equations that MathML can't
  take give the warning `MathNotConverted` and show their source.  The
  vendored KaTeX (`docs/site/vendor/katex/`, the template's three
  KaTeX lines) then has nothing to render.
- **Pictures and stylesheet:** `--linked` (`render.html.assets: linked`)
  writes `essens.css`, `essens.js`, the faces and the pictures to
  `assets/`.  `--pictures linked` is now "the older form of
  `--linked`".  Every page carries Essens's own stylesheet unless
  `render.html.essens-style: none`.  That stylesheet is new; it competes
  with `site.css` and simple.css.
- **`folder-pages`** is in the `essens.yaml` schema (`essens schema
  yaml`), so the RESULTS/README id clash that fails v0.1.4's lint is
  handled once a release has it.

**What to do:** nothing while CI pins v0.1.4.  When a release after
0.1.4 comes out, before moving the pin:
- `--template` becomes `--layout`;
- check `MathNotConverted` over RESEARCH's 203 equations;
- remove KaTeX;
- choose `essens-style` (keep Essens's stylesheet or `none`);
- rebuild and compare.

Until then, a contributor building the site locally needs the v0.1.4
release archive, not a source build.

## Hover text for glossary terms (the local build reporting 0.1.4, 2026-12-02, task 0199)

- **`<abbr title="…">` is dropped, its text kept** (`HtmlNotRead`, a
  note): no hover text.
- **An inline `<svg>` is dropped with everything in it** (`HtmlNotRead`,
  a warning: "active content").  A drawing goes in as a picture file.
- **A Markdown link's title is kept:** `[GCI](G.md#gci "Grid convergence
  index: …")` renders as `<a href="G.html#gci" title="Grid convergence
  index: …">GCI</a>`.  So a term can link to its glossary entry and
  carry the short explanation as hover text, on the site and on GitHub
  alike.
- Evidence: a two-page scratch render (`essens render --scratch --to
  html`), the session's scratchpad, deleted after.

## An SVG file in `<img>` is kept (the local build reporting 0.1.4, 2026-12-02, task 0199)

An inline `<svg>` is dropped (above), but `<img src="gates.svg">` is
copied into the render's assets like a PNG: `essens render --to html
--output page.html validation/stenosis/README.md` wrote
`<img src="assets/bf1c57d6361bc7cc.svg" …>` with the file beside it.  So
a chart meant for the site is an SVG file, never inline.  matplotlib's
SVG with `svg.fonttype = "none"` (text as text) is about a tenth of the
size with paths (rect_duct's 36-gate chart: 52 kB against 146 kB).

## The local build reporting 0.1.4, 2026-12-05: `essens describe` again (design session, decision 0065)

*History: checked again on the 0.1.5 release archive the same day (the
next section); all of it holds there.*

The release is still v0.1.4 (`gh release list --repo Essens-lang/essens`,
2026-12-05).  The local `~/.local/bin/essens` was rebuilt 2026-12-05
00:53 and still says `0.1.4`.  Its `contracts` moved on from 2026-11-17's
all-1.0: bindings 1.1, codes 1.5, command-json 2.3, describe 2.0, editor
1.0, mcp 2.0, schemas 2.2.  Evidence: `essens describe`, `essens describe
styling`, `essens describe layouts`, `essens schema yaml`, `essens css`,
and a scratch build of the whole site with `docs/site.py` patched to
`--layout … --linked` (358 pages, links and anchors all resolved;
the session's scratchpad, deleted after).

**New since 2026-11-17, useful to the site:**
- **A styling contract** (`describe styling`): Essens's look is one
  stylesheet, `essens.css` (39 kB, `essens css` prints it).  A project
  restyles it by setting its custom properties (`--c-*` colours with a
  role each, `--font-display`, `--font-body`, `--font-mono`,
  `--line-height`, …) and styling its selectors, in a stylesheet of its
  own.  "Names are kept: a property or selector here is never renamed";
  values are Essens's to change, and a property the project sets keeps
  the project's value.  Each text colour must reach 4.5:1 on the grounds
  `describe styling` lists with it; a project that changes a colour
  keeps that ratio itself.
- **Dark mode is in the stylesheet:** `:root { color-scheme: light
  dark }` and every colour is `light-dark(…, …)`, so a profile gives
  both values per property.
- **`render.html.stylesheet`** (one path or a list, linked after
  Essens's, so its rules win) is **relative to the page**: on a site
  with pages in subfolders it can't be one fixed path.  A layout can
  link the stylesheet itself (`docs/site.py` fills `@@ROOT@@`).
- **`&[preamble]`** in a layout gives the page's Essens styles and
  script, so a layout that replaces the whole page keeps them.
- **`essens.js`** adds Copy buttons to code blocks and "Copy LaTeX" to
  display equations; headings get a hover `§` before them and a `#`
  self-link after.  The `§` (`h1[id]::before`) takes space in the line,
  so a heading sits indented from the text unless the project
  positions it into the margin.
- **`render.html.source-url`**: each heading links to its source line
  (`…/blob/COMMIT/path#Lnn`).  **`toc-depth`**, **`toc-title`** shape
  `&[toc]`.  **`layouts:`** in `essens.yaml` picks a layout by path
  pattern.
- **MathML** renders RESEARCH's numbered equations with their numbers at
  the right, in the browser's math face (seen in Firefox 2026-12-05).

**Found on the scratch build:**
- **`--linked` writes an `assets/` folder beside the pages of every
  output folder:** 30 folders, each with `essens.css`, `essens.js`,
  `essens-faces.css` and the 9 faces (about 1 MB a copy, 932 kB of it
  faces), so the site grew to 71.6 MB (29.8 MB on 2026-11-11, 237
  pages then).  `asset-base-url` would share one copy, but it is a URL
  (absolute on GitHub Pages, so a local preview from `file://` would
  break).  A project that sets its own faces still gets Essens's faces
  copied (browsers fetch only the faces in use, so it costs disk and
  the Pages upload, not views).
- **`<picture>` is dropped with no diagnostic:** README's hero
  (`<picture>` with dark and reduced-motion `<source>`s around an
  `<img>`) renders as its `<img>` only, the static light PNG.  So the
  site loses the animated WebP and the dark hero GitHub shows.  Lint
  reports `<sub>`, `<label>` and `<t>` as `HtmlNotRead`, but nothing for
  `<picture>` or `<source>`.
- Lint on the docs: 6 warnings, all `HtmlNotRead` (`<sub>` ×2 in README,
  `<label>` in task 0175, `<t>` ×3 in task 0196); no errors.
- Headless Firefox `--screenshot` ignored
  `layout.css.prefers-color-scheme.content-override` in a fresh profile;
  forcing `:root { color-scheme: dark }` in a copy of the stylesheet
  showed the dark scheme.  Snap Chromium can't write to `/tmp`.

## Essens 0.1.5, the release (2026-12-05, task 0172)

The site's pin (`ESSENS_VERSION`, in `.github/workflows/site-build.yml`
since task 0227, 2026-12-07; `docs.yml` before).
Checked on the release archive itself, `essens-v0.1.5-linux-x64.tar.gz`
(published 2026-12-05 09:31 UTC; `essens --version` says `essens
0.1.5`), not on a local build.  Evidence: `essens describe`, `describe
styling`, `describe layouts`, `render --help`, and the whole site built
with it by `docs/site.py` (359 pages), in this session's scratch folder,
deleted after.

- **`contracts`** are the 2026-12-05 local build's: bindings 1.1, codes
  1.5, command-json 2.3, describe 2.0, editor 1.0, mcp 2.0, schemas 2.2.
- **The styling contract** is under `describe styling` → `styling`:
  `properties`, `selectors`, `stable` and `text_colours_and_their_grounds`.
  That list is what `tests/project/test_docs_site.py` copies, with the
  `describe` contract version (2.0).  The test also compares the two
  when an `essens` with that contract is on `PATH`.
- **A layout from `essens.yaml`:** `render.html.layout:
  docs/site/page.html.layout` is read as a path from the yaml's folder
  (0.1.4 read it as a name only).  So `docs/site.py` passes no
  `--template` or `--layout`.  `&[preamble]` in an HTML layout gives the
  links to `assets/essens-faces.css`, `assets/essens.css` and
  `assets/essens.js`.  `&[textus]` and `&[toc]` are as before, and other
  text (`@@ROOT@@`, …) passes through.
- **`render.html.assets: linked`** replaces `pictures: linked`.  It
  still writes an `assets/` folder beside the pages of every output
  folder: 30 on hexmesh's site.  Essens's own files (stylesheet, script,
  faces) are 1 MB a copy, 29.7 MB in all.  The site is 71.7 MB:
  19.4 MB pictures, the rest HTML.  One shared copy is planned for 0.1.6.
- **MathML:** 293 equations on 14 pages, every one converted (no
  `MathNotConverted`; each `span.math-inline` / `div.math-display` holds
  a `<math>`).  RESEARCH has 209.  Display equations keep their numbers
  and get "Copy LaTeX".
- **`folder-pages`:** lint passes with 21 `README.md` and 13
  `RESULTS.md`, with `folder-pages: [RESULTS]` only.  v0.1.4 fails the
  same docs on the first clash: "duplicate document id 'README':
  'README.md' and 'docs/decisions/README.md' both map to the same id".
- **`<picture>` is still dropped with no diagnostic:** the README's hero
  on the site is its `<img>`, the static light PNG.  The fix is planned
  for 0.1.6.
- **Lint on the docs:** 6 warnings, all `HtmlNotRead` (`<sub>` ×2 in
  README, `<label>` in task 0175, `<t>` ×3 in task 0196), no errors.  The
  same as the local build.
- **Time:** 65 s for the whole build, lint included.
- **Print:** Essens's print rules write a link's target after its text,
  relative ones included (`(../GLOSSARY.html#gate)`).  The profile
  hides the header and sidebars.  Checked in headless Chromium's PDF.
- **The repository is still private** (`gh repo view
  Essens-lang/essens`, 2026-12-05).  The docs workflow downloads the
  archive with the `ESSENS_TOKEN` secret, so it stays by hand
  (`workflow_dispatch`).

## Essens 0.1.5 released; 0.1.6 planned (2026-12-05, from the Essens session)

**v0.1.5** was released 2026-12-05 (`gh release list --repo
Essens-lang/essens`): layouts, MathML and the styling contract, as
`describe` showed on the local build above.  Neither of the two findings
above is in it.  Check its behaviour against the release archive, not
`~/.local/bin/essens`.

**Planned for 0.1.6** (the Essens user's decision, relayed by the Essens
session; *planned, not verified*: check each against the 0.1.6 archive
before relying on it):
- a source build reports `0.1.5+dev.<commit>`, so `essens --version`
  tells a local build from a release (today both say the release's
  number);
- `<picture>`/`<source>` passed through, or at least `HtmlNotRead`;
- print shows only absolute links;
- the guide says `README` and `index` need no `folder-pages` entry
  (already the rule);
- GitHub's heading slugs stated as a promise;
- release notes listing what breaks, starting with 0.1.5's, and
  SHA-256 sums attached to each release;
- one shared, relative `assets/` folder, with the faces optional (after a
  short design).

**Waiting for design records in Essens** (not planned yet): a GitHub
Pages recipe and a `setup-essens` action; `&[nav]`; links to files that
aren't documents; a link check on the output; a contrast check; and a
lint for Markdown that reads differently on GitHub.  `&[nav]` and the
links to other files would reopen Essens's 2026-11-10 decision that
these are the project's (decision 0049 item 3), with `docs/site.py` as
the evidence.  If they land, `site.py` gets shorter.  Record that when
it happens.  Recorded on the Essens side in its `docs/CODE-PROJECTS.ess`
(`::cp-hexmesh-advice`).

## Essens 0.1.6 as built, and Mermaid (2026-12-05, from the Essens session; *planned, not verified*)

Built for 0.1.6, not yet pushed or released:
- `--linked --output-dir` writes **one `assets/`** at the output's top,
  linked from every page by a relative path;
- `render.html.fonts: none` leaves Essens's faces out (hexmesh uses
  system faces, decision 0065);
- **`<picture>`:** a `<source media="(prefers-color-scheme: dark)">` with
  a single `srcset` is kept as the figure's dark picture (the page writes
  a `<picture>`).  Any other `<source>` gets `HtmlNotRead`.  README's
  hero has four sources (dark with reduced motion, reduced motion, dark
  WebP, light WebP), so by that rule its animation is still lost and
  three sources warn.  Told to the Essens session the same day, which
  confirmed it: the dark WebP is kept (the media matches exactly; `type`
  is ignored), and the light animation and reduced-motion stills are
  lost on the site.  Essens passes no HTML through: it reads GitHub's
  HTML into its own forms.  So the likely widening is a figure holding a
  list of alternatives (media, type, file).  **Decided (the Essens
  user, 2026-12-05):** 0.1.6 ships the narrow rule as built, keeping
  the dark WebP and the `<img>`'s PNG and warning on the other three
  sources.  The general form, a figure with a list of alternatives read
  from `<picture>`, is designed next and would cover the hero.  hexmesh
  keeps its hero as it is and waits for that form (the design
  session's recommendation).
  **Then built the same day** (Essens commit 807d3b9, for 0.1.6):
  - each `<source>` whose `srcset` names one file becomes one of the
    figure's variants, in order, with its `media` as written;
  - the page writes a `<picture>` with every source (media, srcset, a
    type from the extension), then the `<img>`;
  - each file is copied once into the shared `assets/`;
  - a `srcset` with several files (1x/2x, widths) still warns;
  - Essens's own form is `{ VARIANT media=… src=… }` under a
    `{ FIGURE }`, with `dark=` kept as a shorthand.
  So README's four-source hero should come through whole.  Check on the
  0.1.6 release: light and dark, reduced motion, the files in
  `assets/`.

**Mermaid fences in Markdown** (hexmesh's request, decision 0067):
**declined by the Essens user (2026-12-06).**  This replaces the Essens
session's earlier report (2026-12-05) that fences would be drawn by
`essens exec`.
- In Essens a fenced block stays code in every file, whatever its
  language.
- A diagram must be declared as `{ FIGURE cmd=mermaid output=svg }` over
  its fence, in an `.ess` page, and drawn by `essens exec`.
- The reasons: drawing ` ```mermaid ` by name would make one language
  mean something no other does; letting a processor claim fence
  languages would make the same fence mean different things in
  different projects.
- Recorded in Essens's `docs/CODE-PROJECTS.ess` (`::cp-mermaid`).
- For hexmesh: Markdown can't carry `{ FIGURE }` (decision 0049), so the
  site draws fences itself (`docs/site.py` with `mmdc`, task 0219), or
  shows them as code.  Decision 0067 point 7 is reopened.

## An `<a id>` in a table cell is no anchor on the site (0.1.5, 2026-12-06, task 0217)

- **Found:** a first glossary was a table with `<a id="sicn"></a>` at the
  start of each term's cell.  On GitHub the anchors work.  Built with
  Essens 0.1.5 (`python3 docs/site.py`), all 50 links into it failed
  `no anchor #sicn` and so on.
- **What works:** a heading per term (`### SICN`); its slug is the anchor,
  as in `validation/GLOSSARY.md`.
- **Outside a table too (task 0219):** `<a id="the-loop"></a>` at the
  start of a paragraph in `cli.md` gave the same `no anchor #the-loop`.
  So Essens 0.1.5 drops an inline `<a id>` wherever it is; give an
  anchor a heading.
- **Still so in 0.1.6** (2026-12-09, task 0231): a paragraph of 87
  `<a id>` tags in `API.md` gives none of them in `API.html`, and the
  GUIDE's line of hidden anchors (decision 0070) is gone from
  `GUIDE.html` too.  No link on the site used those, so the build's
  check didn't notice.  They work on GitHub.
- **Why, and the likely fix** (the Essens session, 2026-12-11; *planned,
  not built*, and the Essens user's call): Essens reads an `<a>` only
  when it has an `href`, so an `<a id>` without one is dropped with no
  warning (Essens counts the silent drop as a bug).  The likely fix reads
  `<a id="x"></a>` and `<a name="x">` as an empty labelled span,
  `[]{::x}`, rendered `<span id="x"></span>` and checked by lint like
  any label.  If it ships, `API.md`'s and the GUIDE's hidden anchors land
  on the site with no change here: verify on the release archive.
- **Decided, not built** (the Essens session, 2026-12-12; Essens's
  GITHUB-READER.ess, commit 3d2214c): a "GitHub reader" will read
  GitHub's allowed HTML in `.md` files only, with `<a id>`/`<a name>` as
  the span above.  In `.ess` files no HTML will be read; each tag will get
  `HtmlNotRead` naming the Essens form.  hexmesh has no `.ess` files
  (`git ls-files '*.ess'`: none), so only the `.md` side matters here.
  Not scheduled; the release is the Essens user's call.
- **Built, not released** (the Essens session, 2026-12-12; Essens commit
  2086157, not pushed): in `.md` files `<a id="x"></a>` and
  `<a name="x">` render as `<span id="x"></span>`, ids kept as written
  (`Mesh.load`, `fn-parse_mesh`); lint's `BrokenLink` counts them; an
  `<a id href>` keeps both.  Everything else hexmesh's `.md` uses
  (`<img width>`, `<picture>`, tables) reads as before.  A side effect:
  Essens's history re-derives `.md` versions once (tree format 5).
  *Planned, not verified:* task 0232 checks it on the release archive.
- **Verified on the local build** `0.1.6+dev.2086157a1509` (design
  session, 2026-12-12; the commit is now pushed to Essens, not released).
  The commands were `essens render --to html --fragment <page> -o <file>`
  on the three pages with old anchors and HTML:
  - **every old anchor lands:** `docs/GUIDE.md` 20 of 20 and `API.md` 87
    of 87 `<a id>` are `<span id="…"></span>` in the output;
  - **`<picture>` and `<img>` are kept** (README: one `<picture>`, 12
    `<img>`);
  - **`<sub>` is plain text, with a warning** (`HtmlNotRead`, README lines
    39 and 125, the hero's caption and the metrics' note).  The README is
    the only user page with `<sub>`.  The release's renderer already
    showed those captions at full size, so nothing changes on the site.
    `docs/site.py` fails on errors only, so the warnings don't stop the
    build;
  - **`<sup>` and `<details>`** have no Essens form either (the Essens
    session).  No user page uses `<sup>`; `<details>` is the section
    below;
  - **not checked here:** the table of contents marking (`aria-current`),
    which needs the whole site built.  The site build is heavy and
    waited for the coding session's long run.  Task 0232 checks it on
    the release.
  - A single render reads Essens's history from git first ("715 new
    commits").

## A light and a dark picture: `<picture>` on every page (0.1.6, 2026-12-15, task 0240)

- **One way everywhere:** `<picture><source media="(prefers-color-scheme:
  dark)" srcset="x-dark.png"><img src="x.png" …></picture>`.  GitHub
  shows it by the reader's theme (the README's hero has used it since
  task 0192).  Essens 0.1.6 keeps it on every `.md` page, not only the
  README.  The 2026-12-15 site build had 50 on the Features page and 9
  on the stenosis case's page.
- **Essens renames both files** into `assets/` by hash
  (`../../assets/cd5188f7ce755801.png`), keeping the `media` and adding
  `type="image/png"`.  A check that looks for `-dark` in the shown
  address finds nothing on the site.  Compare the `<img>`'s
  `currentSrc` with its `<source>`'s `srcset` instead.
- **Checked in headless Chromium** with `prefers-color-scheme` emulated,
  at 1366 px, on seven pages (the README, the gallery and Features, a
  case's page and its RESULTS, the sections chapter, the validation
  glossary).  Each shows every dark source in dark and none in light,
  with no broken picture.
- **Not used:** GitHub's `#gh-dark-mode-only` fragment.  The site
  doesn't read it, so a page would show both pictures there.
- No new `HtmlNotRead`: the build's 10 warnings are the ones before.

## No site search and no meta tags (0.1.6 and 0.1.7, 2026-12-15, task 0249)

- **Found:** the v0.1.7 release notes (2026-12-12, `gh release view
  v0.1.7 -R Essens-lang/essens`) name no site search, page description,
  Open Graph tags or sitemap.  `essens search` (0.1.6) is a
  command-line full-text search over `.ess` files: nothing on a
  rendered page.  `essens --help` has no command that writes an index,
  a sitemap or a 404 page.
- **So:** `docs/site.py` builds them itself.  The layout's
  `@@META@@` marker takes the description and preview tags.  The site
  gets `_static/search-index.js` (the reader pages' titles and headings,
  42 kB) with `_static/search.js` behind a box in the header, plus
  `404.html`, `sitemap.xml` and `robots.txt`.
- **The HTML comments** that mark the CLI chapter's sample outputs
  (task 0248) are left out of the page.  *Corrected 2026-12-22:* the
  `HtmlNotRead` warnings for them were 0.1.6's.  The 0.1.7 release
  lints them without a warning.  The build's remaining 10 warnings come
  from `<sub>` and from placeholders in records (see *Seven questions
  answered*, item 6).

## `<details>` is not folded (0.1.6 release, 2026-12-09, task 0231)

- **Found:** a page with `<details><summary>Details</summary>`, a
  blank line, then Markdown (a paragraph, a table, a list) and
  `</details>`, rendered by the 0.1.6 release archive (`essens render
  --scratch --to html`).  Lint gives `HtmlNotRead` for `<details>` and
  for `<summary>`.  The HTML has no `<details>`: the summary's text is
  a paragraph of its own, and the Markdown inside is rendered, open.
- **So:** a fold reads on GitHub as a fold, on the site as a stray
  paragraph.  Use a plain subsection (`**Details**`) instead.  Nothing
  in `essens describe` names a fold form.

## A ` ```mermaid ` fence is code (0.1.5, 2026-12-06, task 0219)

- **How 0.1.5 marks it:** `<pre><code class="language-mermaid">…</code></pre>`,
  the source HTML-escaped (`--&gt;`, `&#39;`), and no diagnostic.
- `docs/site.py` finds that block and puts the drawn SVGs in its place
  ([mermaid.md](mermaid.md)).  A change in that markup would leave the
  code on the site; `tests/project/test_diagrams.py` feeds `site.py` the
  block as 0.1.5 writes it.

## Raw HTML tables keep their cells, not their attributes (0.1.5, 2026-12-07, task 0223)

- **Evidence:** a page holding `<table><tr><td align="center"><a href="x.md"><img
  src="tee.png" width="180"></a><br><code>Tee</code></td></tr></table>`,
  rendered with `essens render --scratch --to html`: 0 diagnostics; the
  output has `<table><tbody><tr><td><a href="x.md"><img src="data:…">`.
  `align` and `width` are gone, with no `HtmlNotRead`.
- **So:** a grid of pictures as a Markdown table of `[![alt](img)](link)`
  cells looks the same on GitHub and the site; a raw table loses its
  centring and image sizes on the site.  `docs/guide/networks.md`'s
  fittings grid uses the Markdown form.

## Code fences other than Essens are left uncoloured (0.1.5, 2026-12-08, task 0228)

- **Found:** a ` ```python `, ` ```bash `, ` ```cpp ` or ` ```json `
  fence becomes `<pre><code class="language-X">`, its text escaped
  (`&`, `<`, `>`, `"` and `'` as `&#39;`) and ending in a newline, with
  no spans: Essens colours only Essens code (`.essens-hl-*`).  The
  design session saw the same in 0.1.6+dev (`essens describe
  text-types`: `lang` is a label), 2026-12-08.
- **Evidence:** a scratch page rendered with 0.1.5 (`essens render`);
  the site's 180 such blocks before this task.
- **What hexmesh does:** `docs/site.py` colours them itself at build
  time with Pygments (`colour_code`; pinned in `site-build.yml`),
  keeping the wrapper and the exact text, and `hexmesh.css` colours
  six roles from the palette.  If Essens colours other languages, this
  pass can go; the Essens session is told through the user.


## Essens 0.1.6 released: the planned points verified (2026-12-08, task 0224)

**v0.1.6** was released 2026-12-06.  Checked on the release archive
(`essens-v0.1.6-linux-x64.tar.gz`, `sha256sum -c SHA256SUMS
--ignore-missing`: OK), not on a local build.  The release notes have a
"What breaks for you" section, as promised.
- **Contracts** (`essens --version --format json`, `describe`): bindings
  1.1, codes 1.5, command-json 2.3, describe 2.0, editor 1.0, mcp 2.0,
  schemas **2.3** (2.2 in 0.1.5: `render.html.fonts`).  A source build
  from after the release reported codes 1.6 the same day.
- **Versions:** the archive reports `essens 0.1.6`; a source build
  reports `0.1.6+dev.<commit>` (`0.1.6+dev.e575b9d08856` here).
  Verified.  `docs/site.py` prints which it found.
- **One `assets/`:** `render --output-dir` (with `assets: linked`)
  writes one `assets/` at the output's top; pages one folder down link
  `../assets/…`.  Verified: 1 asset folder; the site 46 MB (0.1.5:
  about 72 MB), `assets/` 20 MB (191 files: 158 PNG, 29 SVG, 2 WebP,
  `essens.css`, `essens.js`).
- **`render.html.fonts: none`:** no font files and no `@font-face` in
  `essens.css`.  Verified.
- **`<picture>`:** README's four-source hero is written as a
  `<picture>` with the four `<source>`s in order (media as written, a
  `type` from the extension) and the `<img>`; each file copied once into
  `assets/`, byte for byte.  No `HtmlNotRead` for it.  In headless
  Chrome (schemes forced): light `hero.webp` and dark `hero-dark.webp`
  animate; both reduced-motion schemes show their still PNG.
  Verified, so task 0226's `restore_hero` is gone.
- **Print:** only full addresses print their target
  (`a[href*="://"]::after` in `essens.css`): print media in headless
  Chrome, the glossary's 462 relative links and the Poiseuille sheet's
  403 show none, their one absolute link each does.  Verified.
- **README and index naming:** `describe output` says "A README or index
  file is named by its folder".  Verified.
- **`HtmlNotRead` now** (6 warnings on the site's sources): `<sub>` in
  README (2), `<label>` in task 0175, `<t>` in task 0196 (3).  Kept as
  text; none fails the build.

## *On this page* doesn't mark the section being read (0.1.6, 2026-12-09, task 0230)

- **Found:** the TOC Essens renders (`<nav id="essens-toc"
  class="essens-toc">`, a nested `<ol>` of `#id` links; the layout's
  `&[toc]`) shows no current entry.  `essens.js` doesn't track
  scrolling, and `describe styling` names no current-entry selector
  (0.1.6, checked 2026-12-09 by the design session).
- **hexmesh adds it:** `docs/site/toc.js` (40 lines, deferred, copied as
  a static file) sets `aria-current="location"` on the entry of the
  last heading above a line 15 % down the viewport, and `hexmesh.css`
  styles it.  It works from the markup above, so a change to the TOC's
  id or link form breaks it; the build's `check_toc` fails a page with
  the TOC that doesn't load the script.
- **A passive scroll listener, not an IntersectionObserver** (measured
  in Chrome, 2026-12-09): a jump to 20 % or 90 % of RESEARCH left the
  observer's mark on the old section, because every heading passed the
  line between two frames and none intersected it.
- **If Essens adds a current entry,** drop `toc.js`, its layout tag and
  `check_toc`, and keep the style on Essens's selector.  For the Essens
  session, through the user (asked 2026-12-09, task 0230).

## Essens marks the current TOC entry itself (built, not released; 2026-12-09)

Reported by the Essens session (commit cc45017, not pushed or released);
**planned, not verified.**
- `essens.js` sets `aria-current="location"` on the link in every
  `nav.essens-toc` on the page (a layout's `&[toc]` and a `{ TOC }`
  alike).  It updates from the scroll position at most once a frame;
  hexmesh's `IntersectionObserver` finding (task 0230) is Essens's
  recorded reason.
- **Current section:** the last whose heading has passed a quarter of
  the way down the window.  At the page's end, the last heading in
  sight.  Nothing is marked before the first heading.
- **Stable selector**, in `describe styling`'s navigation group:
  `nav.essens-toc a[aria-current="location"]`.  Essens's own style: ink,
  bold, a gold underline (no layout shift).  A profile restyles it with
  that selector.
- **For hexmesh:** on a release with it, drop `docs/site/toc.js`, its
  layout tag and `site.check_toc`, and restyle the stable selector in
  `hexmesh.css` (task 0232).
- **Code highlighting** in Essens's colours, at render time with no
  script, is a draft (`HIGHLIGHTING.ess`) awaiting the Essens user's
  decision.  hexmesh keeps Pygments (task 0228) until it ships.

## The TOC mark and `<a id>` on the 0.1.7 release (2026-12-15, task 0232)

Checked on the release archive `essens-v0.1.7-linux-x64.tar.gz`
(`essens --version`: `essens 0.1.7`), with the whole site built
(`toc.js` taken out for the check) and driven in headless Chromium.
- **Verified:** `describe styling` lists `nav.essens-toc
  a[aria-current="location"]` in its navigation group.  `essens.js`
  marks on load and on scroll, at most once a frame, with the quarter
  line and the page's-end rule as reported above.  Its default style is
  ink, bold, with a gold underline.  On the sections page, a validation
  sheet and RESEARCH, light and dark, the right entry is marked at the
  top, after a jump to 60 % and at the page's end.
- **What differs from `toc.js`:** Essens doesn't scroll a TOC that is
  taller than its column.  The marked entry then leaves the column:
  - on RESEARCH (74 entries) after the jump and at the end, at 900 px;
  - on `docs/api/network.html` (27 entries) at its end, in a 650 px
    window;
  - pages with over 30 entries: RESEARCH, `docs/integrations/gmsh.md`,
    the gallery's Features page.
  `toc.js` scrolls only the TOC column, by the entry's overflow plus
  16 px.  For the Essens session, through the user: keep the marked
  entry in sight in a scrolling TOC, without scrolling the page.
- **`<a id>` in `.md` (2086157) is in 0.1.7: verified.**  All 87 of
  `API.md`'s and 20 of `docs/GUIDE.md`'s hidden anchors are `<span
  id="…">` on the site.  The build's link check (`site.check_links`)
  accepts a link to the longest, `API.html#tee-run_length-…`, and to a
  GUIDE anchor, and reports `API.html#no-such-old-anchor`.  So decision
  0072's "every old anchor still lands" holds on the site from 0.1.7, the
  follow-up 0231 left.
- **`HtmlNotRead`:** 10 warnings on the site's sources, as on 0.1.6; the
  build passes.
- **hexmesh on 0.1.7 (task 0232, design's answer of 2026-12-15).**
  - **Essens marks** the entry.  `toc.js` is gone.  The 0230 look is
    restyled onto `.site-toc nav.essens-toc a[aria-current="location"]`,
    with `text-decoration: none` against Essens's underline.
  - **`docs/site/toc-follow.js`** (19 lines) only keeps the marked entry
    in sight.  It watches `aria-current` with a `MutationObserver` and
    scrolls the TOC column, never the page.
  - **Checked** at 1366 × 650 on RESEARCH, Features and
    `docs/api/network.html`, light and dark: 27 stops down each page
    and a jump to the end.  At every stop an entry is marked and in
    sight, and the page stays put.  With the follower emptied, the
    entry leaves the column on RESEARCH from about half-way and on
    `network.html` near its end.
  - **When an Essens release scrolls its own TOC,** delete
    `toc-follow.js`, its layout tag, its `STATIC` entry and its entry in
    `site.TOC_SCRIPTS`.

## Seven questions answered (0.1.7+dev.9d29b6a, 2026-12-22, from the Essens session)

The design session asked these on 2026-12-15.  The Essens session
answered on 2026-12-22.  It checked against its tree at 9d29b6a (0.1.7
plus one commit) and its design records.  "Planned" means only a draft
record exists; the Essens user has decided none of these points.

1. **Keep the marked TOC entry in sight: not planned.**  `markPlace()`
   in Essens's `essens.js` sets and clears `aria-current` and never
   scrolls.  No Essens record mentions scrolling the TOC.  The Essens
   session calls it a small change to propose, but nobody has decided
   it.  *So:* keep `docs/site/toc-follow.js`.
2. **`<details>`/`<summary>`: not built, an open point.**
   `GITHUB-READER.ess` (`::gr-open`) lists "`<details>`, `<sup>`,
   `<sub>`, when Essens has forms for them".  Essens has no fold
   form.  Both tags still lint `HtmlNotRead` and keep their content as
   text.  *So:* plain subsections, as now.
3. **Site search: not planned.**  `CODE-PROJECTS.ess`
   (`::cp-why-site`): "A site is not Essens's to build".  Navigation,
   index pages and templates are the project's.  `essens search`
   stays command-line only.  *So:* keep `site.py`'s index and
   `search.js`.
   **Follow-up (2026-12-22, from the Essens session; after 0.1.7,
   unreleased, not verified here):**
   - **Fixed:** Essens's commit e084317 (on its `main`, in the next
     release) fixed `essens extract --type section`.  Until then every
     section's `"text"` was empty.
   - **What it gives now:** one entry per section, `{doc_id, heading,
     level, label?, text, subsections}`.
     - `text` is the section's own body, up to the next heading of any
       level, so nothing is counted twice.
     - `.md` files work the same.
     - `--section LABEL` selects one section.
     - `subsections` is still always `[]`.
   - **Still missing:** the anchor of an unlabelled heading.  A
     labelled heading's anchor is its label.  A draft record,
     `docs/ANCHORS.ess` (180b56d, under discussion, not decided),
     proposes an `anchor` field in `essens outline` and `essens
     extract`, read from where the renderers decide ids, for indexes,
     sidebars and TOCs.  Lasting links stay labels.
   - **For hexmesh:** once both are released, `site.py`'s search index
     could come from `essens extract --type section docs/*.md …`,
     without its own slugs or HTML parsing.  It could also index body
     text, which today's 42 kB index (titles and headings only) leaves
     out.  Until then, no change.
   - **How a `.md` heading's id is made** (the Essens session, checked
     on e084317, 2026-12-22; not verified here):
     - "## The \`run\` command" → `the-run-command`;
     - "## What's new in 0.4?" → `whats-new-in-04`;
     - "## Štigler" → `štigler`: non-ASCII letters are kept and
       lowercased, as GitHub does;
     - a repeated heading takes `-1`, `-2`, … (`notes`, `notes-1`);
     - a heading with no letters or digits → `sec-N`, its position;
     - **a repeat never takes an address already in use, a label
       included.**  "## Notes", "## Notes", "## Notes ::notes-1" give
       `notes`, `notes-2`, `notes-1`.  A slug function outside Essens's
       shared projection would get this wrong.  The ANCHORS.ess draft
       reads its `anchor` field from that projection.
     - The draft now states the rule (`::an-test`, "Character for
       character", Essens afccf44, 2026-12-22).  Its test is to cover
       these six cases in both `.ess` and `.md` files.  It's still a
       draft, and nothing is built.
   - **hexmesh today is safe:** `site.py` reads each h2–h4's id from
     the rendered HTML (`docs/site.py`, class `_Text`), so
     it never makes a slug of its own.  If it switches to `essens
     extract`, it must use the `anchor` field, never a slug made from
     the heading.
   - **Anchors decided and built** (the Essens session, Essens main
     24abc48, 2026-12-22; not released, not verified here):
     - `essens outline` and `essens extract --type section` print
       each heading's and section's `anchor`.  It comes from the same
       DocIndex the renderers use for page ids.
     - A contract test (`anchors_are_the_pages.rs`) holds the six
       cases above, character for character, in `.ess` and `.md`.
     - Command JSON goes from 2.3 to 2.4.
     - Fixed along the way: identical headings no longer share one
       label, and a `.md` heading with markup has its text instead of
       `null`.
     - Still open: a heading's `text` differs by reader (a `.ess`
       heading keeps its backticks, a `.md` one gives plain words).
       Anchors are unaffected; a search index showing `text` would
       show backticks for `.ess` pages only, and hexmesh's pages are
       `.md`.
     - hexmesh gets it with the next Essens release, with e084317.
       Then verify the anchors against today's HTML ids on all pages
       before `site.py`'s index is moved to `essens extract`.
4. **Page metadata and site files: partly there.**
   - Already in 0.1.7: `<meta name="description">`, author and
     keywords come from front matter (the `fm-description` slot).  A
     `.md` page has no front matter, so hexmesh's pages get none of
     them.
   - Layouts (`LAYOUTS.ess`, decided) read variables from front
     matter or `essens.yaml` `variables:`.  Text that isn't a slot
     passes through, so the `@@META@@` marker keeps working.
   - Not planned, for the same "a site is the project's" reason:
     Open Graph and Twitter tags, a canonical URL, `sitemap.xml`,
     `robots.txt`, `404.html`.  No hook takes a page's first
     sentence.
   - *So:* keep `site.py`'s step.
5. **Highlighting: a draft, no release.**  `HIGHLIGHTING.ess`
   (2026-11-14) is still under discussion.  It proposes syntect at
   render time, with `tok-*` classes in Essens's colours, no script
   and no network.  Its languages include Python, Bash, JSON and C++,
   with aliases (`py`, `sh`, `shell`, …).  A fence in an unknown
   language stays plain.  If it is decided, it colours all four of
   hexmesh's fence languages.  *So:* keep Pygments until it ships.
6. **HTML comments, `<sub>`, `<sup>`.**
   - **Comments: quiet, on the 0.1.7 release too.**  The scanner drops
     comment tokens and removes an HTML block left empty.  The Essens
     session linted an inline comment, a block comment before a code
     fence and a multi-line one on 0.1.7+dev.9d29b6a: no diagnostics.
     The design session checked the **0.1.7 release** (2026-12-22, the
     `essens-v0.1.7-linux-x64.tar.gz` archive, `essens 0.1.7`, the
     version CI pins):
     - the same three forms: no warning, exit 0;
     - `essens lint --scratch` on each of the 45 tracked `.md` files
       outside the records that hold a comment: no comment warnings
       (only two for `<sub>`);
     - `docs/guide/cli.md` rendered to HTML: no comment in the output.
     **The build's 10 `HtmlNotRead` warnings are not comments.**  Task
     0232 counted 10 on the 0.1.7 archive.  `essens lint --scratch`
     over every tracked `.md` (the local `0.1.7+dev.9d29b6a`,
     2026-12-22) gives exactly 10:
     - two `<sub>` in the README's captions;
     - eight placeholder words written as tags outside code spans, in
       four task records (`<case>` ×2, `<t>` ×3, `<label>`,
       `<level>`, `<path>`; tasks 0175, 0196, 0235, 0244).
     The comment warnings task 0248 met were 0.1.6's.  Putting the
     eight placeholders in backticks would leave the build with the two
     `<sub>` only.
   - **`<sub>`/`<sup>`: no Essens form.**  They still lint
     `HtmlNotRead` (`<sub>` checked again here: one warning), an open
     point in `::gr-open`.
7. **One navigation for every page: not planned.**  `&[nav]` was
   hexmesh's advice 8 (`CODE-PROJECTS.ess` `::tbl-cp-advice`).
   Navigation was decided the project's (2026-11-10), and the Essens
   user put item 8 among those that wait for design records
   (2026-12-05).  No record exists.  Neither a shared navigation file
   nor groups loaded when opened is designed.  *So:* decision 0080
   item 16's deferral to after 1.0 stands; it is hexmesh's to solve.

## Essens 0.1.8, the release: anchors match the site (2026-12-23, design session)

Checked on the release archive itself, `essens-v0.1.8-linux-x64.tar.gz`
(tag v0.1.8; `essens --version` says `essens 0.1.8`; the archive
checks against the release's `SHA256SUMS`), in this session's scratch
folder, deleted after.

- **The whole site builds** with it (`docs/site.py`, 447 pages,
  commit 6e284ae): links and anchors checked, the same two
  `HtmlNotRead` warnings as 0.1.7 (the README's `<sub>`), the search
  index unchanged (88 pages, 42 kB).
- **The one breaking change doesn't touch hexmesh:** 0.1.8 refuses a
  `types:` entry named after an Essens element (`BadSettings`), and
  `essens.yaml` has no `types:`.
- **`anchor` equals the page's id, on every page.**  For each of the
  447 rendered pages with a `.md` source, the `anchor`s of `essens
  outline`, in order, were compared with the `id`s of the page's
  `<h1>`–`<h6>`: identical on all 447, 2817 headings, 22 of them with
  non-ASCII letters and 185 ending in `-N`.  So an index built from
  `outline` or `extract` would link where today's does.
- **`extract --type section`'s `text` keeps prose and list items
  only.**  Tables, code blocks and an image's alt text are left out.
  A test file with a paragraph, a table, an image, a list and a code
  fence gave `Before. after. item one item two`.  On the GUIDE's
  *Learning path*, both tables (the five steps and *Or start where you
  are*) are missing.  hexmesh puts much of its content in tables (the
  learning path, the API tables, the cases tables), so an index of
  `text` would miss it.  Today's index (titles and headings) is
  unaffected.  The Essens session (2026-12-23): not a decision.  The
  e084317 fix gathered only what the old code had tried to read, and
  the help promises "the section's own body".  It has recommended
  including table cells, captions and alt text, and asked about code
  blocks; the change and its timing are the Essens owner's to decide.
- **Command JSON 2.4.**  `outline`'s headings carry `level`, `text`,
  `label`, `anchor`, `children`; `extract`'s sections carry `doc_id`,
  `heading`, `level`, `anchor`, `text`, `subsections`.

## Essens 0.1.9, the release: tables in the section text (2026-12-23, design session)

Checked on the release archive, `essens-v0.1.9-linux-x64.tar.gz` (tag
v0.1.9; `essens --version` says `essens 0.1.9`; the archive checks
against `SHA256SUMS`), in this session's scratch folder, deleted after.
The Essens session says nothing else changed since 0.1.8.

- **The whole site builds** (`docs/site.py`, 449 pages, commit
  a916a89): links and anchors checked, the same two `HtmlNotRead`
  warnings, the search index unchanged (88 pages, 42 kB).
- **`anchor` still equals the page's id** on all 449 pages (2828
  headings), compared as for 0.1.8.
- **`extract --type section`'s `text` now has table cells**, in
  document order, and a cell's words without its markup (`**1** kg`
  → `1 kg`).  The GUIDE's *Learning path* text grows to 1156
  characters, with both tables.  Code blocks stay out (the Essens
  owner's decision).
- **Alt text only for an image in its own paragraph.**  `![block
  alt](x.svg)` alone in a paragraph gives `block alt`; an image inside a
  sentence or a link (`Text ![inline alt](x.svg) after.`, `[![linked
  alt](b.svg)](…)`) gives nothing.  In hexmesh that is the badges (the
  README, the GUIDE's *Open in Colab*, `guide/install.md`), so an index
  of `text` would miss little.  Told to the Essens session, 2026-12-23.
- **For hexmesh's search index:** `essens extract --type section` could
  now index page text and tables with the right anchors.  Whether to
  move `site.py`'s index to it is a design question, not decided;
  today's index (titles and headings) stays.

## Essens 0.1.10, the release: alt text of inline images (2026-12-23, design session)

Checked on the release archive, `essens-v0.1.10-linux-x64.tar.gz` (tag
v0.1.10; `essens --version` says `essens 0.1.10`; the archive checks
against `SHA256SUMS`), in this session's scratch folder, deleted
after.  The Essens session says the alt text fix (f3f7a7e) is the
only change since 0.1.9.

- **The whole site builds** (`docs/site.py`, 449 pages, commit
  5e21d4e, which pins 0.1.9; 0.1.10 passes its version check): links
  and anchors checked, the same two `HtmlNotRead` warnings, the search
  index unchanged (88 pages, 42 kB).
- **`anchor` still equals the page's id** on all 449 pages (2829
  headings).
- **Every image gives its alt text** in `extract --type section`: on
  its own, in a sentence, in a link and in a table cell.  The test file
  of the 0.1.9 section gives `Before. block alt Text inline alt after.
  linked alt linked. a b cell alt 1 kg`.  The GUIDE's *Learning path*
  now includes *Open in Colab* (1169 characters).
- **The pin stays 0.1.9** (task 0262): the site doesn't use extract's
  text, so 0.1.10 changes nothing it shows.  A full-text search index
  from `essens extract` would want 0.1.10 or later; that is a design
  question, not decided.
