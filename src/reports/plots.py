from __future__ import annotations

import argparse
import struct
import zlib
from pathlib import Path

import pandas as pd


def prepare_xy_table(
    frame: pd.DataFrame,
    x: str,
    y: str,
    label: str | None = None,
) -> pd.DataFrame:
    """Return a minimal plot-ready x/y table without depending on plotting libraries."""
    required = {x, y}
    if label is not None:
        required.add(label)
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"frame is missing plot columns: {sorted(missing)}")

    columns = [x, y] + ([label] if label is not None else [])
    return frame[columns].copy()


def build_final_plot_artifacts(
    table_path: Path = Path("reports/tables/m5_scale_stability.csv"),
    plot_dir: Path = Path("artifacts/plots"),
) -> list[Path]:
    """Render the four final PNG evidence plots from the Phase 8 source table.

    The renderer intentionally uses a tiny stdlib PNG backend so final artifacts do not depend on
    a local matplotlib install. The plots are presentation aids; source CSVs remain the canonical
    evidence tables.
    """
    frame = pd.read_csv(table_path)
    _validate_scale_plot_table(frame)
    plot_dir.mkdir(parents=True, exist_ok=True)

    paths = [
        plot_dir / "rmse_rank_vs_inventory_cost_rank.png",
        plot_dir / "rank_disagreement_by_lead_time.png",
        plot_dir / "cost_regret_by_uncertainty_source.png",
        plot_dir / "stockout_cost_vs_fill_rate.png",
    ]
    _draw_scatter(
        frame["rmse_rank"],
        frame["inventory_cost_rank"],
        paths[0],
        x_min=0,
        y_min=0,
    )
    lead_time = (
        frame.groupby("lead_time_days", as_index=False)["rank_disagreement_rate"]
        .mean()
        .sort_values("lead_time_days")
    )
    _draw_bar(lead_time["rank_disagreement_rate"], paths[1], y_min=0, y_max=1)
    regret = (
        frame.groupby("forecast_uncertainty_source", as_index=False)["cost_regret_vs_best"]
        .mean()
        .sort_values("cost_regret_vs_best", ascending=False)
    )
    _draw_bar(regret["cost_regret_vs_best"], paths[2], y_min=0)
    _draw_scatter(
        frame["fill_rate"],
        frame["stockout_cost"],
        paths[3],
        x_min=0,
        x_max=1,
        y_min=0,
    )
    _write_plot_readme(plot_dir, paths, table_path)
    return paths


def _validate_scale_plot_table(frame: pd.DataFrame) -> None:
    required = {
        "rmse_rank",
        "inventory_cost_rank",
        "lead_time_days",
        "rank_disagreement_rate",
        "forecast_uncertainty_source",
        "cost_regret_vs_best",
        "stockout_cost",
        "fill_rate",
    }
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(f"scale plot table missing required columns: {sorted(missing)}")
    if frame.empty:
        raise ValueError("scale plot table must not be empty")


def _draw_scatter(
    x_values: pd.Series,
    y_values: pd.Series,
    path: Path,
    x_min: float | None = None,
    x_max: float | None = None,
    y_min: float | None = None,
    y_max: float | None = None,
) -> None:
    canvas = _Canvas()
    xs = x_values.astype(float).tolist()
    ys = y_values.astype(float).tolist()
    bounds = _Bounds(
        x_min=min(xs) if x_min is None else x_min,
        x_max=max(xs) if x_max is None else x_max,
        y_min=min(ys) if y_min is None else y_min,
        y_max=max(ys) if y_max is None else y_max,
    ).expanded()
    canvas.draw_axes()
    for index, (x_value, y_value) in enumerate(zip(xs, ys)):
        x_pixel = bounds.scale_x(x_value)
        y_pixel = bounds.scale_y(y_value)
        canvas.circle(x_pixel, y_pixel, radius=4, color=_PALETTE[index % len(_PALETTE)])
    canvas.write_png(path)


def _draw_bar(
    values: pd.Series,
    path: Path,
    y_min: float | None = None,
    y_max: float | None = None,
) -> None:
    canvas = _Canvas()
    ys = values.astype(float).fillna(0.0).tolist()
    if not ys:
        raise ValueError("bar values must not be empty")
    lower = min(ys) if y_min is None else y_min
    upper = max(ys) if y_max is None else y_max
    bounds = _Bounds(x_min=0, x_max=max(len(ys), 1), y_min=lower, y_max=upper).expanded()
    canvas.draw_axes()
    bar_width = max(8, int((canvas.plot_width / max(len(ys), 1)) * 0.6))
    for index, value in enumerate(ys):
        x_center = canvas.left + int((index + 0.5) * canvas.plot_width / len(ys))
        y_zero = bounds.scale_y(0.0)
        y_value = bounds.scale_y(value)
        canvas.rectangle(
            x_center - bar_width // 2,
            min(y_zero, y_value),
            x_center + bar_width // 2,
            max(y_zero, y_value),
            color=_PALETTE[index % len(_PALETTE)],
        )
    canvas.write_png(path)


class _Bounds:
    def __init__(
        self,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        width: int = 900,
        height: int = 560,
        left: int = 70,
        right: int = 30,
        top: int = 30,
        bottom: int = 60,
    ):
        self.x_min = float(x_min)
        self.x_max = float(x_max)
        self.y_min = float(y_min)
        self.y_max = float(y_max)
        self.width = width
        self.height = height
        self.left = left
        self.right = right
        self.top = top
        self.bottom = bottom

    def expanded(self) -> _Bounds:
        x_min, x_max = _expanded_range(self.x_min, self.x_max)
        y_min, y_max = _expanded_range(self.y_min, self.y_max)
        return _Bounds(
            x_min=x_min,
            x_max=x_max,
            y_min=y_min,
            y_max=y_max,
            width=self.width,
            height=self.height,
            left=self.left,
            right=self.right,
            top=self.top,
            bottom=self.bottom,
        )

    def scale_x(self, value: float) -> int:
        plot_width = self.width - self.left - self.right
        return self.left + int((float(value) - self.x_min) / (self.x_max - self.x_min) * plot_width)

    def scale_y(self, value: float) -> int:
        plot_height = self.height - self.top - self.bottom
        scaled = (float(value) - self.y_min) / (self.y_max - self.y_min)
        return self.height - self.bottom - int(scaled * plot_height)


def _expanded_range(lower: float, upper: float) -> tuple[float, float]:
    if lower == upper:
        padding = 1.0 if lower == 0 else abs(lower) * 0.1
        return lower - padding, upper + padding
    padding = (upper - lower) * 0.06
    return lower - padding, upper + padding


class _Canvas:
    def __init__(self, width: int = 900, height: int = 560):
        self.width = width
        self.height = height
        self.left = 70
        self.right = 30
        self.top = 30
        self.bottom = 60
        self.plot_width = self.width - self.left - self.right
        self.pixels = bytearray([255, 255, 255] * self.width * self.height)

    def draw_axes(self) -> None:
        axis_color = (45, 52, 64)
        self.line(self.left, self.top, self.left, self.height - self.bottom, axis_color)
        self.line(
            self.left,
            self.height - self.bottom,
            self.width - self.right,
            self.height - self.bottom,
            axis_color,
        )

    def rectangle(self, x0: int, y0: int, x1: int, y1: int, color: tuple[int, int, int]) -> None:
        for y in range(max(0, y0), min(self.height, y1 + 1)):
            for x in range(max(0, x0), min(self.width, x1 + 1)):
                self.set_pixel(x, y, color)

    def circle(
        self,
        x_center: int,
        y_center: int,
        radius: int,
        color: tuple[int, int, int],
    ) -> None:
        radius_squared = radius * radius
        for y in range(y_center - radius, y_center + radius + 1):
            for x in range(x_center - radius, x_center + radius + 1):
                if (x - x_center) ** 2 + (y - y_center) ** 2 <= radius_squared:
                    self.set_pixel(x, y, color)

    def line(
        self,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        color: tuple[int, int, int],
    ) -> None:
        dx = abs(x1 - x0)
        dy = -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        error = dx + dy
        x, y = x0, y0
        while True:
            self.set_pixel(x, y, color)
            if x == x1 and y == y1:
                break
            twice_error = 2 * error
            if twice_error >= dy:
                error += dy
                x += sx
            if twice_error <= dx:
                error += dx
                y += sy

    def set_pixel(self, x: int, y: int, color: tuple[int, int, int]) -> None:
        if x < 0 or x >= self.width or y < 0 or y >= self.height:
            return
        offset = (y * self.width + x) * 3
        self.pixels[offset : offset + 3] = bytes(color)

    def write_png(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        raw_rows = bytearray()
        row_stride = self.width * 3
        for y in range(self.height):
            raw_rows.append(0)
            start = y * row_stride
            raw_rows.extend(self.pixels[start : start + row_stride])
        chunks = [
            _png_chunk(b"IHDR", struct.pack("!IIBBBBB", self.width, self.height, 8, 2, 0, 0, 0)),
            _png_chunk(b"IDAT", zlib.compress(bytes(raw_rows), level=6)),
            _png_chunk(b"IEND", b""),
        ]
        path.write_bytes(b"\x89PNG\r\n\x1a\n" + b"".join(chunks))


def _png_chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack("!I", len(data))
        + kind
        + data
        + struct.pack("!I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def _write_plot_readme(plot_dir: Path, paths: list[Path], table_path: Path) -> None:
    plot_dir.mkdir(parents=True, exist_ok=True)
    readme = plot_dir / "README.md"
    readme.write_text(
        "\n".join(
            [
                "# Plot Artifacts",
                "",
                f"These PNGs are generated from `{table_path}`.",
                "The CSV source tables remain the canonical evidence.",
                "",
                *[f"- `{path.name}`" for path in paths],
                "",
            ]
        ),
        encoding="utf-8",
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build final O1 PNG plot artifacts.")
    parser.add_argument(
        "--table-path",
        type=Path,
        default=Path("reports/tables/m5_scale_stability.csv"),
        help="Phase 8 scale-stability CSV source table.",
    )
    parser.add_argument(
        "--plot-dir",
        type=Path,
        default=Path("artifacts/plots"),
        help="Directory where PNG plot artifacts are written.",
    )
    return parser


def main() -> None:
    args = _build_parser().parse_args()
    paths = build_final_plot_artifacts(table_path=args.table_path, plot_dir=args.plot_dir)
    for path in paths:
        print(f"wrote {path}")


_PALETTE = [
    (36, 99, 181),
    (216, 95, 38),
    (68, 140, 83),
    (128, 87, 169),
    (190, 72, 95),
    (76, 148, 166),
]


if __name__ == "__main__":
    main()
