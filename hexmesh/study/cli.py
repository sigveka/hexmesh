"""The study command: ``hexmesh study run|status|export study.json``,
``hexmesh study warm-start study.json SOURCE TARGET`` (task 0266; not
promised for 1.0), or
``python3 -m hexmesh.study …`` from a checkout.  ``hexmesh-study`` is its
old name, kept through 1.x with a notice (decision 0061)."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import STAGES, PreflightFailed, StudyError, export, load_study, run, status, warm_start


def main(argv=None, prog=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["_mesh"]:                      # the mesh stage's worker
        from .stages import mesh_worker
        d, fmt, walls = argv[1:4]
        return mesh_worker(Path(d), fmt, walls == "1")
    if prog is None:
        prog = ("python3 -m hexmesh.study" if Path(sys.argv[0]).name == "__main__.py"
                else Path(sys.argv[0]).name)
    if prog == "hexmesh-study":
        print("note: `hexmesh-study` is now `hexmesh study`; the old name keeps working "
              "through 1.x.", file=sys.stderr)
    ap = argparse.ArgumentParser(prog=prog,
                                 description="Run a hexmesh parameter study: mesh every variant of a "
                                             "study file, see how far it got, export arrays.",
                                 epilog="examples:\n  hexmesh study run study.json --jobs 4\n"
                                        "  hexmesh study status study.json\n"
                                        "  hexmesh study export study.json\n"
                                        "  hexmesh study warm-start study.json 3f2a 9c1e",
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    r = sub.add_parser("run", help="preflight, then mesh, every variant")
    r.add_argument("study", type=Path)
    r.add_argument("--stage", choices=STAGES,
                   help="the last stage to run (default: the study file's last)")
    r.add_argument("--jobs", type=int, help="mesh processes at once (default: the study's, 1)")
    r.add_argument("--keep-going", action="store_true",
                   help="mesh the variants that pass preflight even if some fail")
    r.add_argument("--force", action="store_true",
                   help="run cases even while other pytest or OpenFOAM runs are active")
    s = sub.add_parser("status", help="count the variants per status")
    s.add_argument("study", type=Path)
    e = sub.add_parser("export", help="write aligned arrays per topology key")
    e.add_argument("study", type=Path)
    w = sub.add_parser("warm-start",
                       help="start one variant's case from another's solution (same topology key)",
                       description="Copy SOURCE's latest fields (internalField only) into "
                                   "TARGET's initial time, when the two variants have one "
                                   "topology key and their OpenFOAM meshes number cells and "
                                   "faces alike.  Not promised for 1.0.")
    w.add_argument("study", type=Path)
    w.add_argument("source", help="the finished variant: its hash, or a unique prefix")
    w.add_argument("target", help="the variant to start: its hash, or a unique prefix")
    args = ap.parse_args(argv)
    try:
        study = load_study(args.study)
        if args.command == "run":
            if args.jobs is not None and args.jobs < 1:
                ap.error("--jobs must be >= 1")
            rows = run(study, args.stage, jobs=args.jobs, keep_going=args.keep_going, log=print,
                       force=args.force)
            print(f"manifest: {study.output / 'study.csv'} ({len(rows)} variants)")
        elif args.command == "warm-start":
            fields = warm_start(study, args.source, args.target)
            print(f"copied {len(fields)} field(s): {', '.join(fields) or '-'}")
        elif args.command == "status":
            for k, n in sorted(status(study).items()):
                print(f"{k}: {n}")
        else:
            for key, path in export(study).items():
                print(f"{key}: {path}")
    except PreflightFailed as e:
        print(e, file=sys.stderr)
        return 2
    except StudyError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    except OSError as e:
        print(f"error: {e.filename or args.study}: {e.strerror or e}", file=sys.stderr)
        return 1
    return 0

