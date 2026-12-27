"""Command line entry point."""

import argparse
import json
import re
import sys
from datetime import date, datetime

from gauge import __version__, cost, registry, report, rollup, spend, status, statusline


def _dims(text: str) -> list:
    dims = [d.strip() for d in text.split(",") if d.strip()]
    unknown = [d for d in dims if d not in rollup.DIMS]
    if unknown or not dims:
        raise ValueError(f"gauge spend: unknown dimension {', '.join(unknown) or text!r}; "
                         f"use {', '.join(rollup.DIMS)}")
    return dims


def run_spend(args) -> int:
    try:
        by = _dims(args.by)
    except ValueError as e:
        print(e, file=sys.stderr)
        return 2
    got = spend.collect(since=args.since, host=args.host)
    if args.project and args.project not in {p["id"] for p in registry.load()}:
        got["warnings"].append(f"spend: project {args.project} is not in the registry")
    # hopper's workers run in Claude Code, and leave no session log (spec 026-03).
    if args.host in (None, "claude"):
        lines = (report.not_counted(p["path"], p["id"], args.since) for p in registry.load()
                 if args.project in (None, p["id"]))
        got["warnings"].extend(filter(None, lines))
    records = got["records"]
    if args.project:
        records = [r for r in records if r.get("project") == args.project]
    pending = spend.pending(got["unpriced"], args.project)
    shown = (args.host,) if args.host else rollup.HOSTS
    try:
        rolled = rollup.rollup(records, pending, by, got["warnings"], shown)
    except rollup.MixedUnits as e:
        print(e, file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(rolled, indent=1, sort_keys=False))
    else:
        sys.stdout.write(rollup.markdown(rolled))
    return 0


def _since(text: str) -> datetime:
    """A day or a minute in local time. `fromisoformat` takes more, and more on a later Python."""
    form = re.fullmatch(r"\d{4}-\d\d-\d\d(T\d\d:\d\d)?", text, re.ASCII)
    try:
        if form:
            at = datetime.strptime(text, "%Y-%m-%dT%H:%M" if form[1] else "%Y-%m-%d")
            at = at.astimezone()
            at.astimezone()  # the report converts it again, which can fail at the calendar's ends
            return at
    except (ValueError, OverflowError, OSError):
        pass
    raise argparse.ArgumentTypeError(
        f"must be YYYY-MM-DD or YYYY-MM-DDTHH:MM, in local time, not {text!r}")


def run_report(args) -> int:
    try:
        data = report.build(".", args.since)
    except report.ReportError as e:
        print(f"gauge: {e}", file=sys.stderr)
        return 2
    sys.stdout.write(json.dumps(data, indent=1) + "\n" if args.json else report.text(data))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="gauge", description="What your agents built, what it cost, and what is stuck.")
    parser.add_argument("--version", action="version", version=f"gauge {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    p_report = commands.add_parser(
        "report", help="what hopper built here, what waits for you, what is stuck, its cost")
    p_report.add_argument("--since", type=_since, metavar="WHEN",
                          help="YYYY-MM-DD or YYYY-MM-DDTHH:MM, in local time")
    p_report.add_argument("--json", action="store_true", help="the same as data")
    p_spend = commands.add_parser("spend",
                                  help="spend by project, activity, release, spec and slice")
    p_spend.add_argument("--by", default=",".join(rollup.DEFAULT_BY),
                         help=f"comma list of: {', '.join(rollup.DIMS)} "
                              f"(default: {','.join(rollup.DEFAULT_BY)})")
    p_spend.add_argument("--since", metavar="YYYY-MM-DD")
    p_spend.add_argument("--host", choices=rollup.HOSTS)
    p_spend.add_argument("--project", metavar="OWNER/NAME")
    fmt = p_spend.add_mutually_exclusive_group()
    fmt.add_argument("--json", action="store_true", help="the JSON report (the contract)")
    fmt.add_argument("--md", action="store_true", help="markdown tables (default)")
    p_status = commands.add_parser("status",
                                   help="release progress, forecast, RAG and attention")
    p_status.add_argument("--project", metavar="OWNER/NAME")
    p_status.add_argument("--history-days", type=int, default=120,
                          help="how far back git history is read (default: 120)")
    p_status.add_argument("--today", metavar="YYYY-MM-DD", type=date.fromisoformat,
                          help=argparse.SUPPRESS)  # tests pin the day
    sfmt = p_status.add_mutually_exclusive_group()
    sfmt.add_argument("--json", action="store_true", help="the JSON report (the contract)")
    sfmt.add_argument("--md", action="store_true", help="markdown (default)")
    p_line = commands.add_parser(
        "statusline", help="one line of release health for Claude Code's statusline")
    p_line.add_argument("--today", metavar="YYYY-MM-DD", type=date.fromisoformat,
                        help=argparse.SUPPRESS)  # tests pin the day
    p_line.add_argument("--live", action="store_true",
                        help="compute the line now, without the cache (slow)")
    p_line.add_argument("--refresh", metavar="JSON", help=argparse.SUPPRESS)  # spec 024
    args = parser.parse_args(argv)
    if args.command == "report":
        return run_report(args)
    if args.command == "statusline":
        if args.refresh is not None:
            statusline.refresh(args.refresh, args.today)
            return 0
        text = (statusline.live if args.live else statusline.main)(sys.stdin, args.today)
        try:
            if text:
                sys.stdout.write(text + "\n")
                sys.stdout.flush()
        except (BrokenPipeError, KeyboardInterrupt):  # Claude Code cancelled the run
            pass
        return 0
    try:
        if args.command == "spend":
            return run_spend(args)
        releases = status.build(args.project, args.history_days, args.today)
    except (registry.RegistryError, cost.CostError) as e:
        print(f"gauge: {e}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(releases, indent=1))
    else:
        sys.stdout.write(status.markdown(releases))
    return 0


if __name__ == "__main__":
    sys.exit(main())
