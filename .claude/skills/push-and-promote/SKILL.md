---
name: push-and-promote
description: Push hexmesh to next and promote main when CI is green. For the maintainer only, who can push to next; contributors open a pull request.
---

**For the maintainer only.**  Without push rights to `next`, open a
pull request instead (CONTRIBUTING.md, *How changes are made*).  The
rules are CLAUDE.md's *Pushing*.

1. The `pre-push` skill first.  List `git log --oneline
   origin/next..HEAD`, and ask the user's OK for exactly those commits.
2. `git push origin HEAD:next`.  Never push to `main`.
3. Watch the run slowly, one watcher at a time: `gh run list --branch
   next --limit 2`, then `gh run watch <id> -i 120`.  The docs site
   builds on every push to `next`.  Outside a docs push it isn't
   required, but fix a failure before the next promotion.
4. When the `tests passed` gate is green: `python3 tools/promote.py
   <sha>`.  The push's OK covers this promotion.  macOS doesn't gate
   (decision 0083): don't wait for its runner.  When `promote.py`
   prints a macOS job as *failed*, open a task for it; *cancelled*
   (no runner) needs nothing until a release.
5. A job that failed on a timing limit, a runner's network or no
   runner: rerun that job only (`gh run rerun <id> --failed`), and
   promote only when the gate is green.
6. A real failure: the fix is a new commit and a new push, which needs
   a new OK.
7. Tags go only on a commit `main` carries:
   [docs/RELEASING.md](../../../docs/RELEASING.md).
