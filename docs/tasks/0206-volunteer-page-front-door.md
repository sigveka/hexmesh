# 0206 — The volunteer page teaches only the front door: one shared tag for every open level

- **Status:** in progress (2026-11-29; the push waits for 0203 on `main`)
- **Decision:** [0061](../decisions/0061-cli-ergonomics.md) (one story;
  `python3 -m validation`); [0044](../decisions/0044-volunteer-runs.md)
- **Depends on:** 0203 promoted to `main`.
- **Blocks:** none.  Before 1.0, with 0203.

Ground rules for all tasks: [README](README.md#ground-rules).

**Why.**  The user (2026-11-29): "volunteer page should only teach new
commands".  The page still teaches the `volunteer-bend-2` tag's commands,
because that tag predates `python3 -m validation` (0203's Agent notes).

**The tag:** one shared tag for every level open to volunteers,
**`volunteer-3`**, unless the user names another before it is pushed.
Per-case tags only made sense with per-case commands.

**Do.**
1. **The page and the cards** name `volunteer-3` and teach only the front
   door:
   - `git clone --branch volunteer-3 …`;
   - `python3 -m validation doctor`;
   - `list --open`;
   - `run <case> --level L --contribute`;
   - `check <file>`.
   In POSIX and PowerShell forms.  No `validation.volunteer` commands
   remain on the page, in the cards or in the README; the alias stays in
   the code for the old tags.
2. **Older tags:** one line under the table: "Started from an older tag
   (`volunteer-bend-2`, `volunteer-helical-*`)?  Its own instructions
   still work, and `check` accepts its contributions."  Test that `check`
   accepts a contribution made from each older tag's format.
3. **A newcomer pass** from the page alone, in a fresh clone of the
   commit to be tagged: through `doctor`, `list --open` and `run
   --contribute` on the cheapest open level, or the Poiseuille try-out
   if that is quicker, to a `check` that passes.  Transcript in *Agent
   notes*.
4. **Push, then CI, then promote.  Then the tag** `volunteer-3` on that
   `main` commit, annotated like the others.  The user's OK for the push
   is needed as usual.  The tag was asked for by the user (2026-11-29)
   on this condition; confirm its name with the user when asking for the
   push.

**Accept.**
- The page, cards and README teach only `python3 -m validation`.
- Old tags' contributions are still accepted, under test.
- The newcomer pass is recorded.
- `volunteer-3` is on a promoted commit.

## Agent notes

## Questions for design

## Outcome
