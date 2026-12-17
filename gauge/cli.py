"""Command line entry point."""

import argparse
import sys

from gauge import __version__, registry

NOT_BUILT = "gauge {}: not built yet (see docs/releases/gauge-v1.md)"


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="gauge", description="Where AI spend went, and whether each release will hold.")
    parser.add_argument("--version", action="version", version=f"gauge {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("spend", help="spend by project, activity, release, spec and slice")
    commands.add_parser("status", help="release progress, forecast, RAG and attention")
    args = parser.parse_args(argv)
    try:
        registry.load()
    except registry.RegistryError as e:
        print(f"gauge: {e}", file=sys.stderr)
        return 2
    print(NOT_BUILT.format(args.command), file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
