"""Command line interface for InventoryFlowOpt."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from inventoryflowopt.config import config_summary, load_config
from inventoryflowopt.data.demand_scenarios import (
    sample_demand_scenarios,
    scenario_summary,
    write_scenario_tables,
)
from inventoryflowopt.data.demand_transform import transform_sales_to_demand
from inventoryflowopt.data.m5_loader import load_m5_sales_wide
from inventoryflowopt.evaluation.metrics import write_metrics
from inventoryflowopt.evaluation.oos_simulator import evaluate_policy_oos
from inventoryflowopt.logging_utils import configure_logging
from inventoryflowopt.network.generator import (
    generate_network,
    network_summary,
    write_network_tables,
)
from inventoryflowopt.policies.base_stock import build_base_stock_policy
from inventoryflowopt.policies.newsvendor import build_newsvendor_policy
from inventoryflowopt.policies.schema import write_policy_tables

LOGGER = logging.getLogger(__name__)


def build_parser() -> argparse.ArgumentParser:
    """Build the InventoryFlowOpt CLI parser."""
    parser = argparse.ArgumentParser(
        prog="inventoryflowopt",
        description=(
            "Stochastic inventory placement and replenishment optimization benchmark. "
            "Phase 7 exposes random/reduced SAA and dense-vs-sparse activation ablations "
            "with HiGHS."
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
    sample = subparsers.add_parser(
        "sample-scenarios",
        help="Sample M5-derived SKU-region-day train/OOS demand scenarios.",
    )
    sample.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    sample.add_argument(
        "--sales-csv",
        type=Path,
        required=True,
        help="Path to an M5-style wide sales CSV with d_<n> columns.",
    )
    sample.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for generated scenario tables. Defaults to config outputs.generated_dir.",
    )
    sample.add_argument("--max-items", type=int, help="Optional item limit for local demos.")
    sample.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    sample.add_argument(
        "--train-scenarios",
        type=int,
        help="Number of train scenarios. Defaults to config scenarios.train_scenarios.",
    )
    sample.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    policy = subparsers.add_parser(
        "run-policy",
        help="Run a non-solver heuristic policy and evaluate it on OOS scenarios.",
    )
    policy.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    policy.add_argument(
        "--sales-csv",
        type=Path,
        required=True,
        help="Path to an M5-style wide sales CSV with d_<n> columns.",
    )
    policy.add_argument(
        "--policy",
        choices=("base_stock", "newsvendor"),
        required=True,
        help="Heuristic policy to run.",
    )
    policy.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for policy plan and OOS metrics. Defaults to config outputs.generated_dir.",
    )
    policy.add_argument("--max-items", type=int, help="Optional item limit for local demos.")
    policy.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    policy.add_argument(
        "--train-scenarios",
        type=int,
        help="Number of train scenarios. Defaults to config scenarios.train_scenarios.",
    )
    policy.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    deterministic = subparsers.add_parser(
        "solve-deterministic",
        help="Solve deterministic mean-demand optimization and evaluate OOS.",
    )
    deterministic.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    deterministic.add_argument(
        "--sales-csv",
        type=Path,
        required=True,
        help="Path to an M5-style wide sales CSV with d_<n> columns.",
    )
    deterministic.add_argument(
        "--solver",
        default="highs",
        choices=("highs",),
        help="Open-source solver backend. Phase 4 supports highs.",
    )
    deterministic.add_argument(
        "--output-dir",
        type=Path,
        help=(
            "Directory for deterministic solution tables. Defaults to config outputs.generated_dir."
        ),
    )
    deterministic.add_argument("--max-items", type=int, help="Optional item limit for local demos.")
    deterministic.add_argument(
        "--max-stores", type=int, help="Optional store/region limit for demos."
    )
    deterministic.add_argument(
        "--train-scenarios",
        type=int,
        help="Number of train scenarios. Defaults to config scenarios.train_scenarios.",
    )
    deterministic.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    milp = subparsers.add_parser(
        "solve-milp-activation",
        help="Solve the limited Phase 12B MILP SKU-warehouse activation extension.",
    )
    milp.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    milp.add_argument(
        "--sales-csv",
        type=Path,
        required=True,
        help="Path to an M5-style wide sales CSV with d_<n> columns.",
    )
    milp.add_argument(
        "--solver",
        default="highs",
        choices=("highs",),
        help="Open-source solver backend.",
    )
    milp.add_argument(
        "--fixed-stocking-cost",
        type=float,
        default=0.25,
        help="Fixed cost for each active SKU-warehouse stocking decision.",
    )
    milp.add_argument(
        "--max-active-warehouses-per-sku",
        type=int,
        help="Optional maximum active warehouses per SKU.",
    )
    milp.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for MILP extension artifacts. Defaults to config outputs.generated_dir.",
    )
    milp.add_argument("--max-items", type=int, help="Optional item limit for local demos.")
    milp.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    milp.add_argument(
        "--train-scenarios",
        type=int,
        help="Number of train scenarios. Defaults to config scenarios.train_scenarios.",
    )
    milp.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    saa = subparsers.add_parser(
        "solve-saa",
        help="Solve SAA extensive-form optimization and evaluate OOS.",
    )
    saa.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    saa.add_argument(
        "--sales-csv",
        type=Path,
        required=True,
        help="Path to an M5-style wide sales CSV with d_<n> columns.",
    )
    saa.add_argument(
        "--solver",
        default="highs",
        choices=("highs",),
        help="Open-source solver backend.",
    )
    saa.add_argument(
        "--scenario-mode",
        default="random",
        choices=("random", "reduced"),
        help="SAA scenario selection mode.",
    )
    saa.add_argument(
        "--num-scenarios",
        type=int,
        required=True,
        help="Number of train scenarios to include in the SAA extensive form.",
    )
    saa.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for SAA solution tables. Defaults to config outputs.generated_dir.",
    )
    saa.add_argument("--max-items", type=int, help="Optional item limit for local demos.")
    saa.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    saa.add_argument(
        "--train-scenarios",
        type=int,
        help="Number of sampled train scenarios. Defaults to max(config train, num-scenarios).",
    )
    saa.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    saa.add_argument(
        "--selection-seed",
        type=int,
        help="Seed for random same-budget train scenario selection.",
    )
    saa.add_argument(
        "--activation",
        default="dense",
        choices=("dense", "sparse"),
        help="Fulfillment arc activation mode for the SAA model.",
    )
    saa.add_argument(
        "--activation-top-k",
        type=int,
        default=1,
        help="Warehouses kept per region for sparse activation.",
    )
    benchmark = subparsers.add_parser(
        "run-saa-benchmark",
        help="Run same-budget random SAA controls vs scenario-reduced SAA.",
    )
    benchmark.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    benchmark.add_argument(
        "--sales-csv",
        type=Path,
        required=True,
        help="Path to an M5-style wide sales CSV with d_<n> columns.",
    )
    benchmark.add_argument(
        "--solver",
        default="highs",
        choices=("highs",),
        help="Open-source solver backend.",
    )
    benchmark.add_argument(
        "--num-scenarios",
        type=int,
        required=True,
        help="Scenario budget N for both random and reduced SAA.",
    )
    benchmark.add_argument(
        "--random-seeds",
        default="1,2,3",
        help="Comma-separated random control seeds.",
    )
    benchmark.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for benchmark tables. Defaults to config outputs.generated_dir.",
    )
    benchmark.add_argument(
        "--report-dir",
        type=Path,
        help="Directory for formal report tables. Defaults to config outputs.report_dir.",
    )
    benchmark.add_argument("--max-items", type=int, help="Optional item limit for local demos.")
    benchmark.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    benchmark.add_argument(
        "--train-scenarios",
        type=int,
        help="Train scenario pool size. Defaults to max(config train, num-scenarios).",
    )
    benchmark.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    sparse = subparsers.add_parser(
        "run-sparse-ablation",
        help="Run dense-vs-sparse SAA activation ablation on one scenario set.",
    )
    sparse.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    sparse.add_argument(
        "--sales-csv",
        type=Path,
        required=True,
        help="Path to an M5-style wide sales CSV with d_<n> columns.",
    )
    sparse.add_argument(
        "--solver",
        default="highs",
        choices=("highs",),
        help="Open-source solver backend.",
    )
    sparse.add_argument(
        "--scenario-mode",
        default="random",
        choices=("random", "reduced"),
        help="Scenario selection mode shared by dense and sparse runs.",
    )
    sparse.add_argument(
        "--num-scenarios",
        type=int,
        required=True,
        help="Scenario budget N used by both dense and sparse SAA.",
    )
    sparse.add_argument(
        "--selection-seed",
        type=int,
        help="Seed for random same-budget train scenario selection.",
    )
    sparse.add_argument(
        "--activation-top-k",
        type=int,
        default=1,
        help="Warehouses kept per region by sparse activation.",
    )
    sparse.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for sparse activation tables. Defaults to config outputs.generated_dir.",
    )
    sparse.add_argument(
        "--report-dir",
        type=Path,
        help="Directory for formal report tables. Defaults to config outputs.report_dir.",
    )
    sparse.add_argument("--max-items", type=int, help="Optional item limit for local demos.")
    sparse.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    sparse.add_argument(
        "--train-scenarios",
        type=int,
        help="Train scenario pool size. Defaults to max(config train, num-scenarios).",
    )
    sparse.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    diagnose = subparsers.add_parser(
        "diagnose",
        help="Run Phase 8 stress diagnostics for one config and policy.",
    )
    diagnose.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt stress YAML config.",
    )
    diagnose.add_argument(
        "--sales-csv",
        type=Path,
        required=True,
        help="Path to an M5-style wide sales CSV with d_<n> columns.",
    )
    diagnose.add_argument(
        "--policy",
        default="base_stock",
        choices=("base_stock", "newsvendor", "sparse_saa"),
        help="Policy or optimization plan to diagnose.",
    )
    diagnose.add_argument(
        "--solver",
        default="highs",
        choices=("highs",),
        help="Open-source solver backend for sparse_saa diagnostics.",
    )
    diagnose.add_argument(
        "--scenario-mode",
        default="random",
        choices=("random", "reduced"),
        help="SAA scenario selection mode for sparse_saa diagnostics.",
    )
    diagnose.add_argument(
        "--num-scenarios",
        type=int,
        help="Scenario budget for sparse_saa diagnostics. Defaults to config scenario_budget.",
    )
    diagnose.add_argument(
        "--selection-seed",
        type=int,
        help="Seed for random sparse_saa scenario selection.",
    )
    diagnose.add_argument(
        "--activation-top-k",
        type=int,
        default=1,
        help="Warehouses kept per region by sparse activation diagnostics.",
    )
    diagnose.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for diagnostics table. Defaults to config outputs.generated_dir.",
    )
    diagnose.add_argument(
        "--report-dir",
        type=Path,
        help="Directory for formal diagnostic report table. Defaults to config outputs.report_dir.",
    )
    diagnose.add_argument("--max-items", type=int, help="Optional item limit for local demos.")
    diagnose.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    diagnose.add_argument(
        "--train-scenarios",
        type=int,
        help="Train scenario pool size. Defaults to config scenarios.train_scenarios.",
    )
    diagnose.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    ph = subparsers.add_parser(
        "run-ph-prototype",
        help="Run tiny serial PH-style prototype against extensive-form SAA.",
    )
    ph.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    ph.add_argument(
        "--sales-csv",
        type=Path,
        required=True,
        help="Path to an M5-style wide sales CSV with d_<n> columns.",
    )
    ph.add_argument(
        "--solver",
        default="highs",
        choices=("highs",),
        help="Open-source solver backend.",
    )
    ph.add_argument(
        "--num-scenarios",
        type=int,
        required=True,
        help="Tiny scenario count for the PH-style prototype.",
    )
    ph.add_argument(
        "--algorithm",
        default="serial_consensus",
        choices=("serial_consensus", "progressive_hedging", "mpisppy_ph"),
        help=(
            "PH comparison algorithm. serial_consensus preserves the original one-pass "
            "prototype; progressive_hedging runs a true multi-round quadratic PH loop; "
            "mpisppy_ph runs the optional mpi-sppy backend when MPI is installed."
        ),
    )
    ph.add_argument(
        "--ph-iterations",
        type=int,
        default=3,
        help="Maximum multi-round Progressive Hedging iterations after Iter0.",
    )
    ph.add_argument(
        "--rho",
        type=float,
        default=1.0,
        help="Progressive Hedging quadratic proximal penalty.",
    )
    ph.add_argument(
        "--conv-threshold",
        type=float,
        default=1e-4,
        help="Progressive Hedging primal residual convergence threshold.",
    )
    ph.add_argument(
        "--selection-seed",
        type=int,
        help="Seed for tiny train scenario selection.",
    )
    ph.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for PH prototype table. Defaults to config outputs.generated_dir.",
    )
    ph.add_argument(
        "--report-dir",
        type=Path,
        help="Directory for formal PH prototype report. Defaults to config outputs.report_dir.",
    )
    ph.add_argument("--max-items", type=int, help="Optional item limit for local demos.")
    ph.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    ph.add_argument(
        "--train-scenarios",
        type=int,
        help="Train scenario pool size. Defaults to max(config train, num-scenarios).",
    )
    ph.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    final = subparsers.add_parser(
        "run-final-report",
        help="Build Phase 10 final benchmark tables and markdown report artifacts.",
    )
    final.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    final.add_argument(
        "--sales-csv",
        type=Path,
        required=True,
        help="Path to an M5-style wide sales CSV with d_<n> columns.",
    )
    final.add_argument(
        "--solver",
        default="highs",
        choices=("highs",),
        help="Open-source solver backend.",
    )
    final.add_argument(
        "--num-scenarios",
        type=int,
        required=True,
        help="Scenario budget for final random/reduced SAA rows.",
    )
    final.add_argument(
        "--selection-seed",
        type=int,
        help="Seed for final random SAA scenario selection.",
    )
    final.add_argument(
        "--activation-top-k",
        type=int,
        default=1,
        help="Warehouses kept per region by sparse activation.",
    )
    final.add_argument(
        "--report-dir",
        type=Path,
        help="Directory for final report artifacts. Defaults to config outputs.report_dir.",
    )
    final.add_argument("--max-items", type=int, help="Optional item limit for local demos.")
    final.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    final.add_argument(
        "--train-scenarios",
        type=int,
        help="Train scenario pool size. Defaults to max(config train, num-scenarios).",
    )
    final.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    hero = subparsers.add_parser(
        "run-hero-benchmark",
        help="Build Phase 11 HR-facing hero benchmark and resume packaging artifacts.",
    )
    hero.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    hero.add_argument(
        "--sales-csv",
        type=Path,
        help=(
            "Optional M5-style sales CSV. If omitted, the public synthetic M5-style fixture is "
            "used."
        ),
    )
    hero.add_argument(
        "--solver",
        default="highs",
        choices=("highs",),
        help="Open-source solver backend.",
    )
    hero.add_argument(
        "--num-scenarios",
        type=int,
        required=True,
        help="Scenario budget N for hero random/reduced SAA rows.",
    )
    hero.add_argument(
        "--random-seeds",
        default="1,2,3",
        help="Comma-separated random control seeds.",
    )
    hero.add_argument(
        "--activation-top-k",
        type=int,
        default=1,
        help="Warehouses kept per region by sparse activation.",
    )
    hero.add_argument(
        "--report-dir",
        type=Path,
        help="Directory for hero artifacts. Defaults to config outputs.report_dir.",
    )
    hero.add_argument("--max-items", type=int, help="Optional item limit for local M5 demos.")
    hero.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    hero.add_argument(
        "--synthetic-skus",
        type=int,
        help="SKU count for the public synthetic fixture. Defaults to config network size.",
    )
    hero.add_argument(
        "--synthetic-regions",
        type=int,
        help="Region count for the public synthetic fixture. Defaults to config network size.",
    )
    hero.add_argument(
        "--synthetic-days",
        type=int,
        default=42,
        help="Source days for the public synthetic fixture.",
    )
    hero.add_argument(
        "--train-scenarios",
        type=int,
        help="Train scenario pool size. Defaults to max(config train, num-scenarios).",
    )
    hero.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
    )
    scaleup = subparsers.add_parser(
        "run-scaleup-benchmark",
        help="Build Phase 12A local scale-up dense-vs-sparse SAA benchmark artifacts.",
    )
    scaleup.add_argument(
        "--config",
        type=Path,
        required=True,
        help="Path to an InventoryFlowOpt YAML config.",
    )
    scaleup.add_argument(
        "--sales-csv",
        type=Path,
        help=(
            "Optional M5-style sales CSV. If omitted, the public synthetic M5-style fixture is "
            "used."
        ),
    )
    scaleup.add_argument(
        "--solver",
        default="highs",
        choices=("highs",),
        help="Open-source solver backend.",
    )
    scaleup.add_argument(
        "--num-scenarios",
        type=int,
        required=True,
        help="Scenario budget N for the scale-up dense/sparse comparison.",
    )
    scaleup.add_argument(
        "--selection-seed",
        type=int,
        help="Seed for scale-up random SAA scenario selection.",
    )
    scaleup.add_argument(
        "--activation-top-k",
        type=int,
        default=1,
        help="Warehouses kept per region by sparse activation.",
    )
    scaleup.add_argument(
        "--benchmark-label",
        default="local_scaleup",
        help="Label written into scale-up reports.",
    )
    scaleup.add_argument(
        "--report-dir",
        type=Path,
        help="Directory for scale-up artifacts. Defaults to config outputs.report_dir.",
    )
    scaleup.add_argument("--max-items", type=int, help="Optional item limit for local M5 demos.")
    scaleup.add_argument("--max-stores", type=int, help="Optional store/region limit for demos.")
    scaleup.add_argument(
        "--synthetic-skus",
        type=int,
        help="SKU count for the public synthetic fixture. Defaults to config network size.",
    )
    scaleup.add_argument(
        "--synthetic-regions",
        type=int,
        help="Region count for the public synthetic fixture. Defaults to config network size.",
    )
    scaleup.add_argument(
        "--synthetic-days",
        type=int,
        default=42,
        help="Source days for the public synthetic fixture.",
    )
    scaleup.add_argument(
        "--train-scenarios",
        type=int,
        help="Train scenario pool size. Defaults to max(config train, num-scenarios).",
    )
    scaleup.add_argument(
        "--oos-scenarios",
        type=int,
        help="Number of OOS scenarios. Defaults to config scenarios.oos_scenarios.",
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

    if args.command == "sample-scenarios":
        config = load_config(args.config)
        output_dir = (
            args.output_dir or config.outputs.generated_dir / f"scenarios_{config.experiment.name}"
        )
        sales_rows = load_m5_sales_wide(
            args.sales_csv,
            max_items=args.max_items,
            max_stores=args.max_stores,
        )
        observations = transform_sales_to_demand(
            sales_rows,
            max_skus=config.network.num_skus,
            max_regions=config.network.num_regions,
        )
        bundle = sample_demand_scenarios(
            observations,
            horizon_days=config.network.horizon_days,
            train_scenarios=args.train_scenarios or config.scenarios.train_scenarios,
            oos_scenarios=args.oos_scenarios or config.scenarios.oos_scenarios,
            seed=config.experiment.seed,
        )
        write_scenario_tables(bundle, output_dir)
        LOGGER.info("sampled demand scenarios in %s", output_dir)
        print(json.dumps(scenario_summary(bundle, output_dir), indent=2, sort_keys=True))
        return 0

    if args.command == "run-policy":
        config = load_config(args.config)
        output_dir = (
            args.output_dir
            or config.outputs.generated_dir / f"policy_{args.policy}_{config.experiment.name}"
        )
        network, bundle = _network_and_scenarios(config, args)
        plan = _build_policy(args.policy, network, bundle)
        metrics = evaluate_policy_oos(network, bundle, plan)
        written = [*write_policy_tables(plan, output_dir), write_metrics(metrics, output_dir)]
        LOGGER.info("ran %s policy and wrote outputs in %s", args.policy, output_dir)
        print(
            json.dumps(
                {
                    "policy_name": plan.policy_name,
                    "output_dir": str(output_dir),
                    "tables_written": len(written),
                    "placement_rows": len(plan.placement_rows),
                    "replenishment_rows": len(plan.replenishment_rows),
                    "metrics": metrics.to_row(),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.command == "solve-deterministic":
        from inventoryflowopt.models.deterministic import solve_deterministic_mean
        from inventoryflowopt.models.model_stats import write_model_stats

        config = load_config(args.config)
        output_dir = (
            args.output_dir
            or config.outputs.generated_dir / f"deterministic_{config.experiment.name}"
        )
        network, bundle = _network_and_scenarios(config, args)
        result = solve_deterministic_mean(
            network,
            bundle,
            solver_name=args.solver,
            time_limit_seconds=config.solver.time_limit_seconds,
        )
        written = [
            *write_policy_tables(result.plan, output_dir),
            write_model_stats(result.stats, output_dir),
            write_metrics(
                result.deterministic_metrics,
                output_dir,
                filename="deterministic_metrics.csv",
            ),
            write_metrics(result.oos_metrics, output_dir),
        ]
        LOGGER.info("solved deterministic model and wrote outputs in %s", output_dir)
        print(
            json.dumps(
                {
                    "policy_name": result.plan.policy_name,
                    "solver_name": args.solver,
                    "output_dir": str(output_dir),
                    "tables_written": len(written),
                    "model_stats": result.stats.to_row(),
                    "deterministic_metrics": result.deterministic_metrics.to_row(),
                    "oos_metrics": result.oos_metrics.to_row(),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.command == "solve-milp-activation":
        from inventoryflowopt.models.milp_activation import (
            solve_milp_activation,
            write_milp_activation_rows,
            write_milp_activation_summary,
        )
        from inventoryflowopt.models.model_stats import write_model_stats

        config = load_config(args.config)
        output_dir = (
            args.output_dir
            or config.outputs.generated_dir / f"milp_activation_{config.experiment.name}"
        )
        network, bundle = _network_and_scenarios(config, args)
        result = solve_milp_activation(
            network,
            bundle,
            solver_name=args.solver,
            time_limit_seconds=config.solver.time_limit_seconds,
            fixed_stocking_cost=args.fixed_stocking_cost,
            max_active_warehouses_per_sku=args.max_active_warehouses_per_sku,
        )
        written = [
            *write_policy_tables(result.plan, output_dir),
            write_model_stats(result.stats, output_dir),
            write_metrics(
                result.deterministic_metrics,
                output_dir,
                filename="deterministic_metrics.csv",
            ),
            write_metrics(result.oos_metrics, output_dir),
            write_milp_activation_rows(result.activation_rows, output_dir),
        ]
        write_milp_activation_summary(result, config.outputs.report_dir)
        LOGGER.info("solved limited MILP activation model and wrote outputs in %s", output_dir)
        print(
            json.dumps(
                {
                    "policy_name": result.plan.policy_name,
                    "solver_name": args.solver,
                    "output_dir": str(output_dir),
                    "tables_written": len(written),
                    "binary_variable_count": result.binary_variable_count,
                    "active_pair_count": result.active_pair_count,
                    "model_stats": result.stats.to_row(),
                    "deterministic_metrics": result.deterministic_metrics.to_row(),
                    "oos_metrics": result.oos_metrics.to_row(),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.command == "solve-saa":
        from inventoryflowopt.models.extensive_form_saa import solve_random_saa
        from inventoryflowopt.models.model_stats import write_model_stats
        from inventoryflowopt.scenarios.random_saa import select_random_train_scenarios
        from inventoryflowopt.scenarios.scenario_reduction import (
            reduce_train_scenarios_by_clustering,
        )

        config = load_config(args.config)
        activation_suffix = "" if args.activation == "dense" else f"_{args.activation}"
        output_dir = args.output_dir or config.outputs.generated_dir / (
            f"saa_{args.scenario_mode}{activation_suffix}_N{args.num_scenarios}_"
            f"{config.experiment.name}"
        )
        network, bundle = _network_and_scenarios(
            config,
            args,
            train_scenarios=max(
                args.train_scenarios or config.scenarios.train_scenarios,
                args.num_scenarios,
            ),
        )
        if args.scenario_mode == "random":
            bundle = select_random_train_scenarios(
                bundle,
                scenario_count=args.num_scenarios,
                seed=args.selection_seed or config.experiment.seed,
            )
        else:
            bundle = reduce_train_scenarios_by_clustering(
                bundle,
                scenario_count=args.num_scenarios,
            )
        result = solve_random_saa(
            network,
            bundle,
            scenario_count=args.num_scenarios,
            solver_name=args.solver,
            time_limit_seconds=config.solver.time_limit_seconds,
            scenario_mode=args.scenario_mode,
            activation_mode=args.activation,
            activation_top_k=args.activation_top_k,
        )
        written = [
            *write_policy_tables(result.plan, output_dir),
            write_model_stats(result.stats, output_dir),
            write_metrics(result.train_metrics, output_dir, filename="saa_train_metrics.csv"),
            write_metrics(result.oos_metrics, output_dir),
        ]
        LOGGER.info("solved %s SAA model and wrote outputs in %s", args.scenario_mode, output_dir)
        print(
            json.dumps(
                {
                    "policy_name": result.plan.policy_name,
                    "solver_name": args.solver,
                    "scenario_mode": result.scenario_mode,
                    "activation_mode": result.activation_mode,
                    "activation_top_k": result.activation_top_k,
                    "build_time_seconds": result.build_time_seconds,
                    "active_fulfillment_arc_count": result.active_fulfillment_arc_count,
                    "candidate_fulfillment_arc_count": result.candidate_fulfillment_arc_count,
                    "num_scenarios": result.num_scenarios,
                    "output_dir": str(output_dir),
                    "tables_written": len(written),
                    "model_stats": result.stats.to_row(),
                    "saa_train_metrics": result.train_metrics.to_row(),
                    "oos_metrics": result.oos_metrics.to_row(),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.command == "run-saa-benchmark":
        from inventoryflowopt.evaluation.report_tables import (
            write_saa_benchmark_summary_table,
            write_saa_benchmark_table,
        )
        from inventoryflowopt.evaluation.saa_benchmark import run_same_budget_saa_benchmark

        config = load_config(args.config)
        output_dir = (
            args.output_dir
            or config.outputs.generated_dir
            / f"saa_benchmark_N{args.num_scenarios}_{config.experiment.name}"
        )
        report_dir = args.report_dir or config.outputs.report_dir
        network, bundle = _network_and_scenarios(
            config,
            args,
            train_scenarios=max(
                args.train_scenarios or config.scenarios.train_scenarios,
                args.num_scenarios,
            ),
        )
        result = run_same_budget_saa_benchmark(
            network,
            bundle,
            scenario_count=args.num_scenarios,
            random_seeds=_parse_int_list(args.random_seeds),
            solver_name=args.solver,
            time_limit_seconds=config.solver.time_limit_seconds,
        )
        written = [
            write_saa_benchmark_table(result.rows, output_dir),
            write_saa_benchmark_summary_table(result.summary_rows, output_dir),
            write_saa_benchmark_summary_table(
                result.summary_rows,
                report_dir,
                filename="ablation_scenario_reduction.csv",
            ),
        ]
        LOGGER.info("ran same-budget SAA benchmark and wrote outputs in %s", output_dir)
        print(
            json.dumps(
                {
                    **result.summary(),
                    "output_dir": str(output_dir),
                    "report_dir": str(report_dir),
                    "tables_written": len(written),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.command == "run-sparse-ablation":
        from inventoryflowopt.evaluation.report_tables import (
            write_sparse_activation_ablation_table,
            write_sparse_activation_summary_table,
        )
        from inventoryflowopt.evaluation.sparse_activation_ablation import (
            run_sparse_activation_ablation,
        )

        config = load_config(args.config)
        output_dir = (
            args.output_dir
            or config.outputs.generated_dir
            / f"sparse_ablation_N{args.num_scenarios}_{config.experiment.name}"
        )
        report_dir = args.report_dir or config.outputs.report_dir
        network, bundle = _network_and_scenarios(
            config,
            args,
            train_scenarios=max(
                args.train_scenarios or config.scenarios.train_scenarios,
                args.num_scenarios,
            ),
        )
        result = run_sparse_activation_ablation(
            network,
            bundle,
            scenario_count=args.num_scenarios,
            scenario_mode=args.scenario_mode,
            selection_seed=args.selection_seed or config.experiment.seed,
            activation_top_k=args.activation_top_k,
            solver_name=args.solver,
            time_limit_seconds=config.solver.time_limit_seconds,
        )
        written = [
            write_sparse_activation_ablation_table(result.rows, output_dir),
            write_sparse_activation_summary_table([result.summary_row], output_dir),
            write_sparse_activation_summary_table(
                [result.summary_row],
                report_dir,
                filename="ablation_sparse_activation.csv",
            ),
        ]
        LOGGER.info("ran dense-vs-sparse activation ablation in %s", output_dir)
        print(
            json.dumps(
                {
                    **result.summary(),
                    "output_dir": str(output_dir),
                    "report_dir": str(report_dir),
                    "tables_written": len(written),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.command == "diagnose":
        from inventoryflowopt.evaluation.diagnostics import (
            apply_network_demand_stress,
            build_stress_diagnostics,
            diagnostic_summary,
            write_diagnostic_rows,
        )
        from inventoryflowopt.models.extensive_form_saa import solve_random_saa

        config = load_config(args.config)
        scenario_count = args.num_scenarios or config.scenarios.scenario_budget
        output_dir = (
            args.output_dir
            or config.outputs.generated_dir / f"diagnostics_{config.experiment.name}"
        )
        report_dir = args.report_dir or config.outputs.report_dir
        network, bundle = _network_and_scenarios(
            config,
            args,
            train_scenarios=max(
                args.train_scenarios or config.scenarios.train_scenarios,
                scenario_count if args.policy == "sparse_saa" else 1,
            ),
        )
        stressed_bundle = apply_network_demand_stress(bundle, network)
        if args.policy == "sparse_saa":
            selected = _select_saa_bundle(
                stressed_bundle,
                scenario_mode=args.scenario_mode,
                scenario_count=scenario_count,
                selection_seed=args.selection_seed or config.experiment.seed,
            )
            result = solve_random_saa(
                network,
                selected,
                scenario_count=scenario_count,
                solver_name=args.solver,
                time_limit_seconds=config.solver.time_limit_seconds,
                scenario_mode=args.scenario_mode,
                activation_mode="sparse",
                activation_top_k=args.activation_top_k,
            )
            plan = result.plan
        else:
            plan = _build_policy(args.policy, network, stressed_bundle)

        rows = build_stress_diagnostics(
            network,
            stressed_bundle,
            plan,
            scenario_name=config.experiment.name,
            activation_top_k=args.activation_top_k,
        )
        written = [
            write_diagnostic_rows(rows, output_dir),
            write_diagnostic_rows(rows, report_dir, filename="stress_diagnostics.csv"),
        ]
        summary = diagnostic_summary(rows)
        LOGGER.info("wrote stress diagnostics in %s", output_dir)
        print(
            json.dumps(
                {
                    **summary,
                    "scenario_name": config.experiment.name,
                    "policy": plan.policy_name,
                    "output_dir": str(output_dir),
                    "report_dir": str(report_dir),
                    "tables_written": len(written),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.command == "run-ph-prototype":
        from inventoryflowopt.solvers.ph_prototype import (
            run_serial_ph_prototype_comparison,
            write_ph_prototype_table,
        )
        from inventoryflowopt.solvers.progressive_hedging import (
            run_mpisppy_ph_comparison,
            run_progressive_hedging_comparison,
            write_ph_iteration_history,
        )

        config = load_config(args.config)
        output_dir = (
            args.output_dir
            or config.outputs.generated_dir
            / f"ph_prototype_N{args.num_scenarios}_{config.experiment.name}"
        )
        report_dir = args.report_dir or config.outputs.report_dir
        network, bundle = _network_and_scenarios(
            config,
            args,
            train_scenarios=max(
                args.train_scenarios or config.scenarios.train_scenarios,
                args.num_scenarios,
            ),
        )
        if args.algorithm == "serial_consensus":
            result = run_serial_ph_prototype_comparison(
                network,
                bundle,
                scenario_count=args.num_scenarios,
                selection_seed=args.selection_seed or config.experiment.seed,
                solver_name=args.solver,
                time_limit_seconds=config.solver.time_limit_seconds,
            )
            written = [
                write_ph_prototype_table(result.rows, output_dir),
                write_ph_prototype_table(result.rows, report_dir),
            ]
        elif args.algorithm == "progressive_hedging":
            result = run_progressive_hedging_comparison(
                network,
                bundle,
                scenario_count=args.num_scenarios,
                selection_seed=args.selection_seed or config.experiment.seed,
                solver_name=args.solver,
                time_limit_seconds=config.solver.time_limit_seconds,
                rho=args.rho,
                max_iterations=args.ph_iterations,
                convergence_threshold=args.conv_threshold,
            )
            written = [
                write_ph_prototype_table(result.rows, output_dir),
                write_ph_iteration_history(result.iteration_rows, output_dir),
                write_ph_prototype_table(result.rows, report_dir),
                write_ph_iteration_history(result.iteration_rows, report_dir),
            ]
        else:
            result = run_mpisppy_ph_comparison(
                network,
                bundle,
                scenario_count=args.num_scenarios,
                selection_seed=args.selection_seed or config.experiment.seed,
                solver_name=args.solver,
                rho=args.rho,
                max_iterations=args.ph_iterations,
                convergence_threshold=args.conv_threshold,
            )
            written = [
                write_ph_prototype_table(result.rows, output_dir),
                write_ph_iteration_history(result.iteration_rows, output_dir),
                write_ph_prototype_table(result.rows, report_dir),
                write_ph_iteration_history(result.iteration_rows, report_dir),
            ]
        LOGGER.info("ran %s PH comparison in %s", args.algorithm, output_dir)
        print(
            json.dumps(
                {
                    **result.summary(),
                    "algorithm": args.algorithm,
                    "output_dir": str(output_dir),
                    "report_dir": str(report_dir),
                    "tables_written": len(written),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.command == "run-final-report":
        from inventoryflowopt.evaluation.final_report import (
            build_final_report_package,
            write_final_report_package,
        )

        config = load_config(args.config)
        report_dir = args.report_dir or config.outputs.report_dir
        network, bundle = _network_and_scenarios(
            config,
            args,
            train_scenarios=max(
                args.train_scenarios or config.scenarios.train_scenarios,
                args.num_scenarios,
            ),
        )
        package = build_final_report_package(
            network,
            bundle,
            scenario_count=args.num_scenarios,
            selection_seed=args.selection_seed or config.experiment.seed,
            solver_name=args.solver,
            time_limit_seconds=config.solver.time_limit_seconds,
            activation_top_k=args.activation_top_k,
        )
        written = write_final_report_package(package, report_dir)
        LOGGER.info("wrote Phase 10 final report artifacts in %s", report_dir)
        print(
            json.dumps(
                {
                    **package.summary(),
                    "report_dir": str(report_dir),
                    "tables_written": len(written),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.command == "run-hero-benchmark":
        from inventoryflowopt.evaluation.hero_benchmark import (
            build_hero_benchmark_package,
            write_hero_benchmark_package,
        )

        config = load_config(args.config)
        report_dir = args.report_dir or config.outputs.report_dir
        network, bundle, demand_source = _network_and_hero_scenarios(
            config,
            args,
            train_scenarios=max(
                args.train_scenarios or config.scenarios.train_scenarios,
                args.num_scenarios,
            ),
        )
        package = build_hero_benchmark_package(
            network,
            bundle,
            scenario_count=args.num_scenarios,
            random_seeds=_parse_int_list(args.random_seeds),
            solver_name=args.solver,
            time_limit_seconds=config.solver.time_limit_seconds,
            activation_top_k=args.activation_top_k,
            demand_source=demand_source,
        )
        written = write_hero_benchmark_package(package, report_dir)
        LOGGER.info("wrote Phase 11 hero benchmark artifacts in %s", report_dir)
        print(
            json.dumps(
                {
                    **package.summary(),
                    "report_dir": str(report_dir),
                    "tables_written": len(written),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    if args.command == "run-scaleup-benchmark":
        from inventoryflowopt.evaluation.scaleup_benchmark import (
            build_scaleup_benchmark_package,
            write_scaleup_benchmark_package,
        )

        config = load_config(args.config)
        report_dir = args.report_dir or config.outputs.report_dir
        network, bundle, demand_source = _network_and_hero_scenarios(
            config,
            args,
            train_scenarios=max(
                args.train_scenarios or config.scenarios.train_scenarios,
                args.num_scenarios,
            ),
        )
        package = build_scaleup_benchmark_package(
            network,
            bundle,
            scenario_count=args.num_scenarios,
            selection_seed=args.selection_seed or config.experiment.seed,
            solver_name=args.solver,
            time_limit_seconds=config.solver.time_limit_seconds,
            activation_top_k=args.activation_top_k,
            benchmark_label=args.benchmark_label,
            demand_source=demand_source,
        )
        written = write_scaleup_benchmark_package(package, report_dir)
        LOGGER.info("wrote Phase 12A scale-up benchmark artifacts in %s", report_dir)
        print(
            json.dumps(
                {
                    **package.summary(),
                    "report_dir": str(report_dir),
                    "tables_written": len(written),
                },
                indent=2,
                sort_keys=True,
            )
        )
        return 0

    parser.print_help()
    return 0


def _build_policy(policy_name, network, bundle):
    if policy_name == "base_stock":
        return build_base_stock_policy(network, bundle)
    if policy_name == "newsvendor":
        return build_newsvendor_policy(network, bundle)
    raise ValueError(f"unsupported policy: {policy_name}")


def _network_and_scenarios(config, args, *, train_scenarios=None):
    network = generate_network(config)
    sales_rows = load_m5_sales_wide(
        args.sales_csv,
        max_items=args.max_items,
        max_stores=args.max_stores,
    )
    observations = transform_sales_to_demand(
        sales_rows,
        max_skus=config.network.num_skus,
        max_regions=config.network.num_regions,
    )
    bundle = sample_demand_scenarios(
        observations,
        horizon_days=config.network.horizon_days,
        train_scenarios=train_scenarios or args.train_scenarios or config.scenarios.train_scenarios,
        oos_scenarios=args.oos_scenarios or config.scenarios.oos_scenarios,
        seed=config.experiment.seed,
    )
    return network, bundle


def _network_and_hero_scenarios(config, args, *, train_scenarios=None):
    from inventoryflowopt.evaluation.hero_benchmark import build_public_synthetic_observations

    network = generate_network(config)
    if args.sales_csv:
        sales_rows = load_m5_sales_wide(
            args.sales_csv,
            max_items=args.max_items,
            max_stores=args.max_stores,
        )
        observations = transform_sales_to_demand(
            sales_rows,
            max_skus=config.network.num_skus,
            max_regions=config.network.num_regions,
        )
        demand_source = "M5-style sales CSV"
    else:
        observations = build_public_synthetic_observations(
            config,
            sku_count=args.synthetic_skus,
            region_count=args.synthetic_regions,
            day_count=args.synthetic_days,
        )
        demand_source = "public synthetic M5-style fixture"
    bundle = sample_demand_scenarios(
        observations,
        horizon_days=config.network.horizon_days,
        train_scenarios=train_scenarios or args.train_scenarios or config.scenarios.train_scenarios,
        oos_scenarios=args.oos_scenarios or config.scenarios.oos_scenarios,
        seed=config.experiment.seed,
    )
    return network, bundle, demand_source


def _parse_int_list(value: str) -> list[int]:
    seeds = [int(item.strip()) for item in value.split(",") if item.strip()]
    if not seeds:
        raise ValueError("expected at least one integer seed")
    return seeds


def _select_saa_bundle(bundle, *, scenario_mode: str, scenario_count: int, selection_seed: int):
    from inventoryflowopt.scenarios.random_saa import select_random_train_scenarios
    from inventoryflowopt.scenarios.scenario_reduction import reduce_train_scenarios_by_clustering

    if scenario_mode == "random":
        return select_random_train_scenarios(
            bundle,
            scenario_count=scenario_count,
            seed=selection_seed,
        )
    return reduce_train_scenarios_by_clustering(bundle, scenario_count=scenario_count)


if __name__ == "__main__":
    raise SystemExit(main())
