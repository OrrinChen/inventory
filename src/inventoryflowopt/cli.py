"""Command line interface for InventoryFlowOpt."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from inventoryflowopt.config import config_summary, load_config
from inventoryflowopt.logging_utils import configure_logging

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Build the InventoryFlowOpt CLI parser."""
    parser = argparse.ArgumentParser(
        prog="inventoryflowopt",
        description=(
            "Stochastic inventory placement and replenishment optimization benchmark. "
            "Phase 0 exposes project guardrails and config smoke checks only."
        ),
    )
    parser.add_argument("--verbose", action="store_true", help="Enable debug logging.")

    subparsers = parser.add_subparsers(dest="command")
    describe = subparsers.add_parser(
        "describe-config",
        help="Load a config and print a JSON summary.",
    )
    describe.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the CLI."""
    parser = build_parser()
    args = parser.parse_args(argv)
    configure_logging(verbose=args.verbose)

    if args.command == "describe-config":
        config = load_config(args.config)
        LOGGER.info("loaded config %s", args.config)
        print(json.dumps(config_summary(config), indent=2, sort_keys=True))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
