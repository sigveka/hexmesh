# 0228 — The docs site colours code blocks (Pygments at build time)

- **Status:** ready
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

## Questions for design

## Outcome
