# 0226 — The docs site's animated hero, restored until Essens 0.1.6

- **Status:** done
- **Decision:** [0049](../decisions/0049-docs-site-from-markdown.md),
  [0065](../decisions/0065-docs-site-visual-profile.md).  The user,
  2026-12-07: restore it now rather than wait for 0.1.6.
- **Depends on:** —

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**
- The site's home page shows the hero as a still.
- Essens 0.1.5 drops `<picture>` and keeps its `<img>`, the light PNG
  (`docs/integrations/essens.md`).
- GitHub shows the animated WebP and the dark variant.
- Essens 0.1.6 renders `<picture>` in full, but isn't released (task
  0224).

**Where.**  `docs/site.py`, the site's tests.

**Do.**
1. **Put the `<picture>` back** in the built home page, in place of the
   `<img>` Essens wrote for it.
   - Take the block from `README.md` itself, not a copy in `site.py`,
     so a change to the README carries over.
   - Copy the four hero files it names to the site, and rewrite their
     paths as the other assets' are.
   - Mark the code `# until Essens 0.1.6 (task 0224)`.
2. **Fail loudly:** the build fails if the README's `<picture>` can't
   be found or replaced, rather than shipping the still.  A test.
3. **Check in a browser** (schemes forced as task 0172 did):
   - light: animated;
   - dark: the dark variant;
   - reduced motion: the still.

**Accept.**
- The live home page, after promotion, shows the animated hero: dark
  in dark, still with reduced motion.  Screenshots under *Outcome*.
- The site's build and tests pass.

**Out of scope.**  Other `<picture>` blocks; the 0.1.6 pin (task 0224
removes this code).

## Agent notes

- **Asset names:** Essens's `assets/` names aren't the SHA-256 of the
  file (hero.png is `3789e5d5b03d8aed.png` from Essens; its SHA-256
  starts `3dcbf379`).  The copies take the first 16 hex digits of their
  SHA-256, in the same folder: the same form, and stable per content.
- **Finding Essens's `<img>`:** by its alt text, compared unescaped (the
  alt has an apostrophe, and a string match on an escaped form missed).

## Questions for design

## Outcome

- **`docs/site.py`:** `restore_hero(out, readme)`, marked `# until Essens
  0.1.6 (task 0224)` where `main` calls it.  It takes the one
  `<picture>` block from `README.md`, copies the four files it names
  (hero `.png` and `.webp`, light and dark) to `assets/`, and replaces
  Essens's still `<img>` (found by its alt text) in `README.html`
  before `index.html` is copied from it.  Media queries, `type`,
  `width` and alt text are kept as written.
- **Fails loudly:** no `<picture>` (or more than one) in the README, or
  Essens's `<img>` found other than once, exits the build with a message
  naming the task.  Tests in `test_docs_site.py`: the block replaces the
  still and copies the right bytes; both failures exit.
- **Checked in headless Chrome** on a local build (1300 × 900, schemes
  forced by `emulateMediaFeatures`; frames 1.5 s apart):

  | Scheme | File chosen | Animated |
  |---|---|---|
  | light | `hero.webp` | yes |
  | dark | `hero-dark.webp` | yes |
  | light, reduced motion | `hero.png` | no |
  | dark, reduced motion | `hero-dark.png` | no |

  Screenshots: [light](img/0226-hero-light.png),
  [dark](img/0226-hero-dark.png), [reduced motion](img/0226-hero-reduced.png).
- **Cost:** the site grows by 4.5 MB (the two WebPs, 2.2 and 2.0 MB).
- **The live site** (after promotion to d9a5e8e and its deploy,
  2026-12-07): `https://sigveka.github.io/hexmesh/index.html` has the
  `<picture>` with its four sources, and headless Chrome picks the same
  files as on the local build: light and dark animate, both
  reduced-motion schemes show their still.
- **Task 0224** removes `restore_hero`, its call and its tests when the
  pin moves to 0.1.6.
- **Tests:** test_docs_site, test_readme, test_docs_form,
  test_architecture, test_ci_changes 266 passed; ruff and mypy clean.
