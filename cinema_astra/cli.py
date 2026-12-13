"""A single command for planning, generation, asset handoff and editing."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from .assets import project_lock
from .engine import Engine
from .plan import load
from .render import render
from .routes import FilmError, describe


def main(argv=None):
    parser = argparse.ArgumentParser(prog="cinema-astra")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("routes", help="List capabilities and known price evidence without network access")
    for name in ("plan", "prepare", "run", "resume", "import", "reconcile", "render"):
        cmd = commands.add_parser(name)
        cmd.add_argument("plan", type=Path)
        if name != "plan":
            cmd.add_argument("--project", type=Path, required=True)
        if name == "run":
            cmd.add_argument("--asset", action="append")
            cmd.add_argument("--max-new-jobs", type=int, default=1)
            cmd.add_argument("--handoff", action="store_true",
                             help="Export for an authenticated connector instead of calling the API")
        if name in ("resume", "import", "reconcile"):
            cmd.add_argument("--job", required=True)
        if name == "import":
            cmd.add_argument("--file", type=Path, required=True)
            cmd.add_argument("--receipt", type=Path)
        if name == "reconcile":
            cmd.add_argument("--ticket", type=Path)
            cmd.add_argument("--failed", action="store_true")
            cmd.add_argument("--charged", type=float)
        if name == "render":
            mode = cmd.add_mutually_exclusive_group()
            mode.add_argument("--animatic", action="store_true")
            mode.add_argument("--rough-cut", action="store_true",
                              help="Use retained moving review takes with a visible label; does not accept them")
    args = parser.parse_args(argv)
    try:
        if args.command == "routes":
            result = describe()
        else:
            plan = load(args.plan)
            if args.command == "plan":
                result = plan.estimate()
            else:
                with project_lock(args.project):
                    engine = Engine(plan, args.project)
                    if args.command == "prepare":
                        result = engine.prepare()
                    elif args.command == "run":
                        result = engine.run(args.asset, max_new_jobs=args.max_new_jobs, handoff=args.handoff)
                    elif args.command == "resume":
                        result = engine.resume(args.job)
                    elif args.command == "import":
                        metadata = json.loads(args.receipt.read_text()) if args.receipt else None
                        result = engine.import_asset(args.job, args.file, metadata)
                    elif args.command == "reconcile":
                        ticket = json.loads(args.ticket.read_text()) if args.ticket else None
                        result = engine.reconcile(args.job, ticket=ticket, failed=args.failed, amount=args.charged)
                    else:
                        assets = engine.review_assets() if args.rough_cut else engine.attempts.accepted()
                        result = {"file": str(render(plan, assets, args.project, draft=args.animatic,
                                                     rough_cut=args.rough_cut,
                                                     log=lambda line: print(line, file=sys.stderr)))}
        print(json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False))
        return 0
    except (FilmError, OSError, ValueError) as e:
        print(f"cinema-astra: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
