# 0228 — The docs site colours code blocks (Pygments at build time)

- **Status:** done
- **Decision:** [0049](../decisions/0049-docs-site-from-markdown.md)
  (no script or outside request at view time),
  [0065](../decisions/0065-docs-site-visual-profile.md) (the palette).
  The user, 2026-12-08: "yes, write it up".
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**
- The site shows Python and shell examples as plain text.  GitHub
  colours the same fences.
- The markup is right: each fence becomes `<pre><code
  class="language-python">`.
- Essens colours only Essens code (`.essens-hl-*`); its `lang` is a
  label (`essens describe text-types`, 0.1.6+dev, 2026-12-08).
- So `docs/site.py` colours the code itself at build time, as it draws
  Mermaid (task 0219).

**Where.**  `docs/site.py`, `docs/site/hexmesh.css`, the docs workflow
(Pygments installed), `docs/integrations/essens.md`, the site's tests.

**Do.**
1. **Highlight at build time.**
   - Each `<pre><code class="language-X">` Essens wrote becomes
     Pygments' spans for X.
   - The fences in user pages today: `python` 32, `bash` 31, `cpp` 7,
     `sh` 6, `json` 3, `text` 2.  `mermaid` stays with task 0219's
     rendering.
   - Unknown or `text`: left as it is.
   - Keep the `<pre><code class="language-X">` wrapper so Essens's
     styles and copy behaviour still apply.  Only the inside changes.
   - Unescape and re-escape the code exactly: the text a reader copies
     is the same before and after.  A test on a block with `<`, `&`
     and `"` in it.
2. **Colours from the palette** (decision 0065), in `hexmesh.css` with
   short class names (Pygments' `nowrap`, or `cssclass` scoped under
   `.site-main pre`):
   - a few roles only: keyword, string, comment, number, name of a
     function or class, operator.  Not a rainbow;
   - `light-dark()` pairs; each colour at 4.5:1 on the code block's
     ground in both schemes (check with the contrast numbers, as 0065
     did);
   - comments are muted but still at 4.5:1.
3. **The workflow** installs Pygments (pin the version).  The docs
   tests run with it.  Locally without it, `site.py` leaves code plain
   and says so.  In CI a missing Pygments fails the build.
4. **Record** in `docs/integrations/essens.md`: Essens 0.1.5/0.1.6
   colour only Essens code; hexmesh colours the rest itself.  Tell the
   Essens session (through the user) in case Essens adds it, so this
   code can go.
5. **Check in a browser,** light and dark: the first-network page and
   the CLI page.  Screenshots under *Outcome*.

**Accept.**
- The site's Python, shell, C++ and JSON blocks are coloured in both
  schemes; every colour at 4.5:1.
- Copying a block gives the same text as the source fence (the test).
- No script or outside request added (task 0223's build check passes).

**Out of scope.**  Inline code; line numbers; a copy button.

## Agent notes

- **Languages coloured** (`site.LEXERS`): the task's `python`, `bash`,
  `sh`, `cpp`, `json`, and the ones the pages may meet: `py`, `pycon`,
  `shell`, `console`, `powershell` (VOLUNTEERS.md), `c`, `yaml`,
  `toml`.  Anything else, `text` and `mermaid` included, stays as Essens
  wrote it.
- **Exact text:** the code is `html.unescape`d, lexed with `stripnl` and
  `ensurenl` off, and formatted with `nowrap`.  The bash lexer still
  adds a final newline to a block without one, so `colour_code` takes
  it back (Essens always ends a block with one, but the pass is exact
  either way).  Pygments escapes `'` as `&#x27;`, Essens as `&#39;`:
  the same text.
- **Classes:** Pygments' short classes with the prefix `hl-`
  (`classprefix`), coloured under `.site-main pre`.  Six roles from the
  palette (contrast on the code ground, light/dark): keyword
  `--c-cerulean` 5.48/6.86, string `--c-verdigris-text` 5.96/8.75,
  comment `--c-comment-lt` italic 5.37/5.76, number `--c-gold-text`
  5.30/8.51, function, class and builtin names `--c-violet`
  6.26/7.44, operator `--c-sienna` 6.13/7.20.  Print resets them to
  the ink, as Essens does its own.
- **Pin:** Pygments 2.21.0 (the current release) in `site-build.yml`,
  with `--require-pygments`.  The docs tests get Pygments through
  pytest; they pass on 2.17.2 (system) and on 2.21.0.

## Questions for design

## Outcome

Done 2026-12-08 (not yet pushed).

- **Files:** `docs/site.py` (`LEXERS`, `pygments_or_none`,
  `colour_code`, `--require-pygments`, the build's count line),
  `docs/site/hexmesh.css` (the six roles; print),
  `.github/workflows/site-build.yml` (`PYGMENTS_VERSION`, the install
  step, the flag), `tests/project/test_docs_site.py` (15 tests: each
  language's block copies as its source byte for byte, other blocks
  untouched, the plain fallback, each role at 4.5:1 in both schemes,
  the roles meeting real tokens, the pin), `CONTRIBUTING.md`,
  `docs/integrations/essens.md`.
- **The build here** (Pygments 2.21.0, Essens 0.1.5, mmdc): 384 pages,
  180 code blocks coloured, 9 diagrams; links, anchors and the outside
  check pass (no script or request added).
- **In a browser** (headless Chrome, 2026-12-08): the first-network and
  CLI pages, light and dark.  The computed colours are the palette's
  pairs on the code ground (#F3F6F9 / #161B22).  Copied text: on four
  guide pages, all 18 blocks' text equals a source fence.
  - ![first network, light](img/0228-first-network-light.png)
  - ![first network, dark](img/0228-first-network-dark.png)
  - ![CLI, light](img/0228-cli-light.png)
  - ![CLI, dark](img/0228-cli-dark.png)
- **For the Essens session (through the user):** Essens 0.1.5 colours
  only Essens code; hexmesh now colours Python, shell, C++ and JSON
  itself with Pygments.  If Essens adds other languages, `colour_code`
  can go.
