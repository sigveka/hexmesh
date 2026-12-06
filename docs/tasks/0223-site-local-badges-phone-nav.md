# 0223 — The docs site: local badges (no request leaves the site), and the sidebar folded on phones

- **Status:** ready
- **Decision:** [0049](../decisions/0049-docs-site-from-markdown.md)
  (no request at view time); [0065](../decisions/0065-docs-site-visual-profile.md)
  (the site's frame).  The user, 2026-12-06: "Local badge files", "Fold
  the nav on phones".
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  Two findings from tasks 0172 and 0216:
- **The five README badges** come from `img.shields.io` (python, gmsh,
  OpenFOAM, version, licence).  They are the only requests that leave
  the live site, against decision 0049.
- **On a phone,** the sidebar shows the open group in full above the
  article: on a validation page, 41 links before any content.

**Where.**  `README.md` (the badges), a new `docs/badges/` or similar
(say where and why), the script that writes them, `tests/project/test_readme.py`
(its version check reads `badge/version-…-` from the shields URL),
`docs/site/hexmesh.css`, `docs/site/page.html.layout`, `docs/site.py`
(the nav markup).

**Do.**
1. **Local badges:** the five as small SVG files in the repository.
   - Write them with a short script from the values the tests already
     check (`hexmesh.__version__`, the Python floor, the gmsh and
     OpenFOAM versions the README states), the shields look kept or
     plainer: say which.
   - The README shows them with `<img>` or `![]()` and a relative path,
     so GitHub and the site both show them with no outside request.
   - Keep the alt text.
2. **The version check:** `test_readme` reads the version from the
   badge's file, or its alt text, in place of the shields URL.  A test
   that every badge file is current (regenerate and compare), so a
   version bump that forgets them fails.
3. **No outside requests:** a check in `docs/site.py`'s build (or a
   test on the built site) that no page has an `http(s)://` `src` or
   stylesheet `href` (links stay allowed).  It fails the build with the
   page and URL.
4. **The phone nav** (`max-width: 50rem` in `hexmesh.css`):
   - the whole sidebar folds into one toggle above the article,
     "Contents", with the current page's title beside it;
   - a `<details>` in the layout is enough, with no script; open on wide
     screens, closed on phones.  If `<details>` can't be open on one and
     closed on the other without a script, say so and use the smallest
     script that does;
   - the article starts on the first screen of a phone (420 × 900) on a
     validation page.  Show it with a screenshot under *Outcome*.
5. **RELEASING.md:** the release steps include regenerating the badges
   (step 2's test also catches it).

**Accept.**
- The built site makes no request outside itself, checked by the build.
- The badges show on GitHub and the site.  `test_readme`'s version
  check passes on the local files.
- On a phone, a validation page's article starts on the first screen.
  Wide screens are unchanged.

**Out of scope.**  Other layout changes; the Essens 0.1.6 pin (task 0224).

## Agent notes

## Questions for design

## Outcome
