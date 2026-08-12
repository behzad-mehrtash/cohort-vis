"""Regenerate the chart gallery used in the project README."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from cohort_vis import cohort_matrix, plot_heatmap, plot_lines

ROOT = Path(__file__).resolve().parents[1]
EVENTS_PATH = ROOT / "examples" / "sample_events.csv"
OUTPUT_DIR = ROOT / "docs" / "images"


def _save(ax: plt.Axes, filename: str) -> None:
    output = OUTPUT_DIR / filename
    ax.figure.savefig(
        output,
        dpi=160,
        bbox_inches="tight",
        facecolor=ax.figure.get_facecolor(),
    )
    plt.close(ax.figure)
    print(f"wrote {output.relative_to(ROOT)}")


def main() -> None:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    events = pd.read_csv(EVENTS_PATH)

    gallery = (
        ("forward", "ratio", "Forward retention ratio", "forward-ratio.png"),
        ("forward", "frequency", "Forward active users", "forward-frequency.png"),
        ("backward", "ratio", "Calendar activity ratio", "backward-ratio.png"),
        ("backward", "frequency", "Calendar active users", "backward-frequency.png"),
    )

    for direction, values, title, filename in gallery:
        matrix = cohort_matrix(
            events,
            freq="M",
            direction=direction,
            values=values,
        )
        ax = plot_heatmap(matrix, title=title, value_format=values)
        _save(ax, filename)

    retention = cohort_matrix(events, freq="M", direction="forward", values="ratio")
    ax = plot_lines(
        retention.iloc[:8],
        title="Retention curves by acquisition cohort",
        value_format="ratio",
    )
    _save(ax, "retention-lines.png")


if __name__ == "__main__":
    main()
