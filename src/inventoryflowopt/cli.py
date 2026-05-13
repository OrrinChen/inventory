"""Command line interface for InventoryFlowOpt."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from inventoryflowopt.config import config_summary, load_config
from inventoryflowopt.logging_utils import configure_logging
from inventoryflowopt.network.generator import (
    generate_network,
    network_summary,
    write_network_tables,
)

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Build the InventoryFlowOpt CLI parser."""
    parser = argparse.ArgumentParser(
        prog="inventoryflowopt",
        description=(
            "Stochastic inventory placement and replenishment optimization benchmark. "
            "Phase 1 exposes config smoke checks and synthetic network generation."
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
    generate = subparsers.add_parser(
        "generate-network",
        help="Generate synthetic two-echelon network CSV tables.",
    )
    generate.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    generate.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for generated network tables. Defaults to config outputs.generated_dir.",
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

    if args.command == "generate-network":
        config = load_config(args.config)
        output_dir = (
            args.output_dir or config.outputs.generated_dir / f"network_{config.experiment.name}"
        )
        network = generate_network(config)
        write_network_tables(network, output_dir)
        LOGGER.info("generated synthetic network tables in %s", output_dir)
        print(json.dumps(network_summary(network, output_dir), indent=2, sort_keys=True))
        return 0

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
