# 0226 — The docs site's animated hero, restored until Essens 0.1.6

- **Status:** ready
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

## Questions for design

## Outcome
