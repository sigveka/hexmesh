---
name: pre-push
description: Check a hexmesh branch before pushing - run the before-push check, then list the unpushed commits and whose they are. Use before asking to push.
---

1. Run `python3 tools/local_check.py --before-push`.  It names the fix
   for whatever fails (a missing ruff or mypy: `python3
   tools/dev_setup.py`).
2. Run `git log --oneline origin/next..HEAD` and show the list.  Say
   which commits are another session's: a push carries them too, and
   each needs the user's OK.
3. Check CLAUDE.md's *Before a push* list, the rules no check enforces.
