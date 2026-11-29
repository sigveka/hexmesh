# 0212 — The six longest geometry functions split into named steps, with docstrings

- **Status:** ready (after 0211)
- **Decision:** [0062](../decisions/0062-maintainability-before-1-0.md) (item 4)
- **Depends on:** 0211 (types guard the refactor).
- **Blocks:** none.  Before 1.0.

Ground rules for all tasks: [README](README.md#ground-rules).

**The functions** (lengths at babe7aa):

| Function | Lines |
|---|---:|
| `hexmesh/assembly/corners.py` `connect_aligned` | 234 |
| `hexmesh/core/spec.py` `core` | 215 |
| `hexmesh/interchange/_build.py` `_place` | 192 |
| `hexmesh/assembly/tee.py` `layout` | 179 |
| `hexmesh/interchange/importers/pcf.py` `read_pcf` | 164 |
| `hexmesh/assembly/wye.py` `_layout` | 156 |

Also, if cheap: `_build._place_chain` (151), `duct_tap`'s `check` and
`layout` (128 and 127).

**Do.**
1. **The baseline first:** mesh every shipped example and the
   validation cases' smallest levels, and record each format-2 mesh
   fingerprint (task 0207) in a JSON in the task's scratch area.  Keep
   the numbers in *Agent notes*, not the meshes.
2. **Split each function** into steps named for what they do, each with
   a docstring saying what it takes, what it returns and which DESIGN or
   RESEARCH section it implements.
   - The public signature doesn't change.
   - Aim for no step over about 60 lines; say where that would hurt
     clarity, and stop there.
   - One function per commit.
3. **Behaviour preserved:** after each commit, the suite passes and every
   fingerprint matches, topology exactly.  A mismatch is a bug in the
   refactor, not a tolerance to widen.
4. **Docstrings across the touched modules:** every function in the six
   modules gets one.  Report the library-wide docstring share before
   (54 %) and after.
5. **No new behaviour, no fixes smuggled in.**  A bug found on the way
   goes in *Agent notes* and gets its own commit with a test.

**Accept.**
- The six functions are split.
- The suite passes and every fingerprint is unchanged.
- The docstring shares are reported.

## Agent notes

## Questions for design

## Outcome
