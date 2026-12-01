"""A run stage's march in chunks, once (task 0213, step 2).

A transient or slowly converging case runs as chunks: the solver to the
next stop, then its state judged.  Every driver's run stage did the same
around its own chunk:

- resume: a record of the chunks so far, read back on a restart;
- the record written before anything is tidied (task 0208: a stop
  between the two must not lose a chunk whose state is gone);
- tidying the chunk's leftovers (old time directories), with
  ``housekeeping.tidy``, which never stops a run;
- the stop: the case's rule, or its limit.

:func:`march` is that loop.  The driver gives the chunk (run the solver,
judge the state, return the chunk's row), the stop rule and the limit
over the rows so far, and what to tidy after each chunk.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Callable

Rows = list[dict]


def march(chunk: Callable[[Rows], dict], *, stop: Callable[[Rows], bool],
          limit: Callable[[Rows], bool] = lambda rows: False, record: Path | None = None,
          after: Callable[[Rows, bool], None] | None = None) -> Rows:
    """Chunks until *stop(rows)* or *limit(rows)*; returns the rows.

    - *chunk(rows)* runs one chunk and returns its row (anything JSON
      can hold);
    - *record*: a file the rows are written to after every chunk, and
      read from first, so a stopped march resumes after its last chunk
      (without it every call starts from no rows);
    - *after(rows, done)* tidies, once the row is recorded; *done* says
      whether this was the last chunk.

    *stop* and *limit* are asked before the first chunk too: a resumed
    march that had finished runs none.  *stop* is asked first, and
    *limit* only when *stop* says no."""
    rows: Rows = (json.loads(Path(record).read_text(encoding="utf-8"))
                  if record is not None and Path(record).exists() else [])
    done = stop(rows) or limit(rows)
    while not done:
        rows.append(chunk(rows))
        if record is not None:
            Path(record).write_text(json.dumps(rows), encoding="utf-8", newline="\n")
        done = stop(rows) or limit(rows)
        if after is not None:
            after(rows, done)
    return rows
