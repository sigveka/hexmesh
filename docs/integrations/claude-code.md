# Claude Code

**Role:** the coding agent the project's agent setup is for (decision
0081 point 1: Claude Code only).  It reads `CLAUDE.md`, the maintainer's
git-ignored `CLAUDE.local.md`, the skills under `.claude/skills/` and the
read-only allow-list in `.claude/settings.json` (task 0257).

**Versions:** Claude Code 2.1.355 (`claude --version`), checked
2026-12-23 (task 0257 step 1).

**Features used:** project memory files, project skills, project and
local permission settings.

## What decision 0081 assumes, checked (2.1.355, 2026-12-23) — *verified*

Method: a scratch git repository with a `CLAUDE.md`, a git-ignored
`CLAUDE.local.md`, two skills and both settings files, each holding a
marker word or a distinct allowed command.  Headless sessions (`claude
-p --permission-mode default`) were asked what their context holds, or
to run the commands; files on disk confirmed what ran.  The memory files
were then checked in this repository's own checkout.

- **A git-ignored `CLAUDE.local.md` beside `CLAUDE.md` is loaded.**  In
  this checkout, a session quoted the local file's first heading and
  one of its rules, and named the file at the repository root.  It loads
  along with `CLAUDE.md`, whose first heading the same kind of session
  quoted.
- **Skills are found under `.claude/skills/<name>/SKILL.md`.**  Both
  scratch skills were offered by name.  Frontmatter isn't required: a
  `SKILL.md` without it was offered under its folder's name, with its
  first line as the description.  With frontmatter, `name` and
  `description` are what the listing shows, so every skill here has
  both (the test checks it).
- **A committed `.claude/settings.json` and a git-ignored
  `.claude/settings.local.json` merge.**  The scratch repository allowed
  `touch a.txt` in the first and `touch b.txt` in the second.  Asked to
  run both and `touch c.txt`, the session ran the first two, and `a.txt`
  and `b.txt` appeared on disk.  The third needed an approval a headless
  session can't give, so it didn't run and `c.txt` didn't appear.

## Known quirks

### An untrusted folder gets no memory and no project allow-list — *verified*
Until the folder is trusted (the dialog of an interactive first run, or
the folder's `hasTrustDialogAccepted` in the user's `~/.claude.json`), a
headless session there loads neither `CLAUDE.md` nor `CLAUDE.local.md`.
It also ignores `.claude/settings.json`'s allow rules, and says so on
stderr: "Ignoring 1 permissions.allow entry from .claude/settings.json:
this workspace has not been trusted".  Skills are still offered.  A
contributor's first session in a fresh clone is interactive, and its
trust dialog covers this.  (2.1.355, 2026-12-23, task 0257.)

### No memory files from a folder under the session's temporary directory — *verified*
After the scratch folder was trusted, its `CLAUDE.md` and
`CLAUDE.local.md` still weren't loaded, though the settings merge and
the skills worked there.  The folder was under the session's own
temporary scratch directory, and the same files load from a normal
checkout.  So test memory files in a checkout, not in a temporary
folder.  The cause isn't known.  (2.1.355, 2026-12-23, task 0257.)

## Open questions

- None open.  A new Claude Code version that changes how memory files,
  skills or settings load is checked the same way and recorded here.
