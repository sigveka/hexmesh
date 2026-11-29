"""Deleting run folders on every platform (task 0208).

On Windows a delete fails while another program holds a handle on the
file or folder: OneDrive or Dropbox syncing it, an antivirus scan, Docker
Desktop's file sharing just after a container exits.  Each holds it for
seconds.  A read-only attribute fails the same way, and ``shutil.rmtree``
doesn't clear it.  So both helpers clear read-only attributes and retry
with a short back-off:

- :func:`tidy` is for housekeeping (older time directories, a source
  case already mapped): if the folder still won't go, it warns once and
  the run goes on; the next chunk tries the leftovers again;
- :func:`remove` is for a fresh start, where leftovers would change the
  run: if the folder still won't go, it raises, naming the likely cause.
"""

from __future__ import annotations

import os
import shutil
import stat
import sys
import time
from pathlib import Path

#: the folder's own words for the likely cause, in every message
CAUSE = ("a synced folder (OneDrive, Dropbox, iCloud Drive, Google Drive) or an antivirus "
         "scan can hold files for a while: keep run folders outside synced folders")
_warned: set[str] = set()


def _writable(func, path, _exc) -> None:
    """``rmtree``'s error handler: make *path* writable (Windows' read-only
    attribute) and its folder too (POSIX: a file in a read-only folder),
    then try the same operation once more; if that fails, its error
    propagates."""
    for p in (path, os.path.dirname(path)):
        try:
            os.chmod(p, os.stat(p).st_mode | stat.S_IWRITE | stat.S_IEXEC * os.path.isdir(p))
        except OSError:
            pass
    func(path)


def _rmtree(path: Path) -> None:
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=_writable)
    else:                                                    # Python 3.11
        shutil.rmtree(path, onerror=lambda f, p, e: _writable(f, p, e))


def _attempt(path: Path, tries: int, wait: float) -> OSError | None:
    """Delete *path*, retrying *tries* times with a doubling *wait*; the
    last error, or None once it is gone."""
    error = None
    for i in range(tries):
        if not path.exists():
            return None
        try:
            _rmtree(path)
            return None
        except OSError as e:
            error = e
            if i + 1 < tries:
                time.sleep(wait * 2 ** i)
    return error if path.exists() else None


def tidy(path: Path, *, tries: int = 5, wait: float = 0.5) -> bool:
    """Delete *path*, a folder the run no longer needs.  Never raises: if
    it can't, warn once per folder (stderr) and return False."""
    path = Path(path)
    error = _attempt(path, tries, wait)
    if error is None:
        return True
    if str(path) not in _warned:
        _warned.add(str(path))
        print(f"warning: couldn't delete {path} ({error}); the run goes on and tries again "
              f"later.  Likely cause: {CAUSE}.", file=sys.stderr, flush=True)
    return False


def remove(path: Path, *, tries: int = 5, wait: float = 0.5) -> None:
    """Delete *path* before a fresh start; raise ``OSError`` with the likely
    cause if it can't."""
    path = Path(path)
    error = _attempt(path, tries, wait)
    if error is not None:
        raise OSError(f"couldn't delete {path} before a fresh start ({error}).  Likely cause: "
                      f"{CAUSE}; or close what has it open, then rerun") from error


#: environment variables Windows sets to the OneDrive folders
ONEDRIVE_VARS = ("OneDrive", "OneDriveCommercial", "OneDriveConsumer")
#: the usual roots of the other sync clients, under the home folder
SYNCED_ROOTS = (("Dropbox", "Dropbox"), ("Google Drive", "Google Drive"),
                ("Google Drive", "My Drive"), ("iCloud Drive", "iCloudDrive"),
                ("iCloud Drive", "Library/Mobile Documents"),
                ("a cloud folder", "Library/CloudStorage"))          # macOS: every provider


def synced_folder(path: Path, env: dict | None = None, home: Path | None = None) -> str | None:
    """The sync service whose folder holds *path* (OneDrive, Dropbox,
    Google Drive, iCloud Drive), or None.  A synced run folder is slow,
    uploads gigabytes and can lock files mid-run."""
    env = os.environ if env is None else env
    home = Path.home() if home is None else Path(home)
    path = Path(os.path.abspath(path))
    roots = [("OneDrive", Path(env[v])) for v in ONEDRIVE_VARS if env.get(v)]
    roots += [(name, home / sub) for name, sub in SYNCED_ROOTS]
    for name, root in roots:
        root = Path(os.path.abspath(root))
        if path == root or root in path.parents:
            return name
    return None


def synced_warning(name: str) -> str:
    """What to say about a run folder inside *name*'s folder."""
    return (f"the run folder is inside {name}: syncing slows the run, uploads gigabytes and "
            "can lock files so a clean-up fails.  Use a folder outside it, such as "
            "C:\\hexmesh-runs\\ on Windows or ~/hexmesh-runs elsewhere (`--dir`, or run "
            "from there)")
