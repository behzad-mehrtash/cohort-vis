"""Matplotlib rendering for cohort matrices.

Styling follows a small, deliberate system:

* sequential single-hue ramp (light -> dark blue) for magnitude in the
  heatmap — never a rainbow;
* a fixed-order categorical palette for up to 8 cohort lines, falling
  back to the sequential ramp (oldest = darkest) when there are more
  cohorts than that, so line identity is still readable;
* recessive chart chrome: hairline grid, muted axis ink, no top/right
  spines;
* unobservable (NaN) cells are simply blank, which is what draws the
  forward/backward triangle.
"""

from __future__ import annotations

from typing import Literal

import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, to_rgb

__all__ = ["plot_heatmap", "plot_lines", "SEQUENTIAL_RAMP", "CATEGORICAL"]

#: light -> dark single-hue (blue) sequential ramp.
SEQUENTIAL_RAMP = [
    "#cde2fb",
    "#b7d3f6",
    "#9ec5f4",
    "#86b6ef",
    "#6da7ec",
    "#5598e7",
    "#3987e5",
    "#2a78d6",
    "#256abf",
    "#1c5cab",
    "#184f95",
    "#104281",
    "#0d366b",
]

#: fixed-order categorical palette (assigned in order, never cycled).
CATEGORICAL = [
    "#2a78d6",
    "#eb6834",
    "#1baf7a",
    "#eda100",
    "#e87ba4",
    "#008300",
    "#4a3aa7",
    "#e34948",
]

_SURFACE = "#fcfcfb"
_INK = "#0b0b0b"
_MUTED = "#898781"
_GRID = "#e1e0d9"
_BASELINE = "#c3c2b7"

_CMAP = LinearSegmentedColormap.from_list("cohort_blues", SEQUENTIAL_RAMP)


ValueFormat = Literal["auto", "frequency", "ratio"]


def _is_ratio(matrix: pd.DataFrame, value_format: ValueFormat) -> bool:
    """Resolve whether values should be formatted as ratios.

    Explicit configuration wins, followed by metadata attached by
    ``cohort_matrix``. The numeric heuristic is retained only for arbitrary
    DataFrames passed with ``value_format="auto"``.
    """
    if value_format not in ("auto", "frequency", "ratio"):
        raise ValueError("value_format must be one of ('auto', 'frequency', 'ratio')")
    if value_format != "auto":
        return value_format == "ratio"

    matrix_values = matrix.attrs.get("values")
    if matrix_values in ("frequency", "ratio"):
        return matrix_values == "ratio"

    vals = matrix.to_numpy(dtype=float)
    finite = vals[np.isfinite(vals)]
    return finite.size > 0 and finite.max() <= 1.0


def _fmt(value: float, ratio: bool) -> str:
    if ratio:
        return f"{value * 100:.0f}%"
    return f"{value:,.0f}"


def _style_axes(ax: plt.Axes) -> None:
    ax.set_facecolor(_SURFACE)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(_BASELINE)
        ax.spines[side].set_linewidth(0.8)
    ax.tick_params(colors=_MUTED, labelsize=9)
    ax.xaxis.label.set_color(_MUTED)
    ax.yaxis.label.set_color(_MUTED)
    ax.title.set_color(_INK)


def _luminance(rgb: tuple[float, float, float]) -> float:
    return 0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]


def plot_heatmap(
    matrix: pd.DataFrame,
    *,
    title: str | None = None,
    annotate: bool = True,
    value_format: ValueFormat = "auto",
    ax: plt.Axes | None = None,
) -> plt.Axes:
    """Render a cohort matrix as an annotated heatmap.

    NaN cells (not yet observable) are left blank — a forward-looking
    matrix reads as a triangle in the upper-left of the rectangle
    (filled left→right), a backward-looking one as a triangle in the
    upper-right (filled right→left).
    """
    if matrix.empty:
        raise ValueError("cannot plot an empty matrix")

    ratio = _is_ratio(matrix, value_format)
    data = matrix.to_numpy(dtype=float)
    n_rows, n_cols = data.shape

    if ax is None:
        fig_w = max(6.0, 0.85 * n_cols + 2.4)
        fig_h = max(3.2, 0.5 * n_rows + 1.6)
        fig, ax = plt.subplots(figsize=(fig_w, fig_h), dpi=150)
        fig.patch.set_facecolor(_SURFACE)

    masked = np.ma.masked_invalid(data)
    cmap = _CMAP.with_extremes(bad=_SURFACE)  # blank, not gray — the triangle stays clean

    mesh = ax.pcolormesh(
        masked,
        cmap=cmap,
        edgecolors=_SURFACE,
        linewidth=2,
        vmin=0,
        vmax=(1.0 if ratio else np.nanmax(data)),
    )
    ax.invert_yaxis()  # oldest cohort on top

    ax.set_xticks(np.arange(n_cols) + 0.5)
    ax.set_xticklabels(
        [str(c) for c in matrix.columns],
        rotation=0 if n_cols <= 14 else 45,
        ha="center" if n_cols <= 14 else "right",
    )
    ax.set_yticks(np.arange(n_rows) + 0.5)
    ax.set_yticklabels([str(i) for i in matrix.index])
    ax.set_xlabel("period offset" if str(matrix.columns.name) == "period_offset" else "calendar period")
    ax.set_ylabel("cohort")

    if annotate:
        norm = mesh.norm
        for r in range(n_rows):
            for c in range(n_cols):
                v = data[r, c]
                if not np.isfinite(v):
                    continue
                cell_rgb = to_rgb(cmap(norm(v)))
                color = "#ffffff" if _luminance(cell_rgb) < 0.45 else _INK
                ax.text(c + 0.5, r + 0.5, _fmt(v, ratio), ha="center", va="center", fontsize=8, color=color)

    cbar = ax.figure.colorbar(mesh, ax=ax, shrink=0.8, pad=0.02)
    cbar.outline.set_visible(False)
    cbar.ax.tick_params(colors=_MUTED, labelsize=8)
    if ratio:
        cbar.ax.yaxis.set_major_formatter(lambda x, _: f"{x * 100:.0f}%")

    if title:
        ax.set_title(title, fontsize=12, pad=12)
    _style_axes(ax)
    ax.tick_params(length=0)
    ax.figure.tight_layout()
    return ax


def plot_lines(
    matrix: pd.DataFrame,
    *,
    title: str | None = None,
    value_format: ValueFormat = "auto",
    ax: plt.Axes | None = None,
) -> plt.Axes:
    """Render a cohort matrix as one line per cohort.

    With up to 8 cohorts each line takes the next slot of the fixed
    categorical palette and a legend is drawn.  With more cohorts than
    that, lines are colored on the sequential ramp from oldest (dark)
    to newest (light) and only the first and last cohorts are labeled.
    """
    if matrix.empty:
        raise ValueError("cannot plot an empty matrix")

    ratio = _is_ratio(matrix, value_format)
    n = len(matrix.index)

    if ax is None:
        fig, ax = plt.subplots(figsize=(9, 5), dpi=150)
        fig.patch.set_facecolor(_SURFACE)

    x = np.arange(len(matrix.columns))

    if n <= len(CATEGORICAL):
        colors = CATEGORICAL[:n]
        labeled = set(range(n))
    else:
        # oldest cohort darkest so recency reads as lightness
        samples = np.linspace(1.0, 0.15, n)
        colors = [_CMAP(s) for s in samples]
        labeled = {0, n - 1}

    for i, (cohort, row) in enumerate(matrix.iterrows()):
        y = row.to_numpy(dtype=float)
        label = str(cohort) if i in labeled else None
        ax.plot(
            x,
            y,
            color=colors[i],
            linewidth=2,
            label=label,
            marker="o",
            markersize=3.5,
            markeredgecolor=_SURFACE,
            markeredgewidth=0.8,
        )

    ax.set_xticks(x)
    ax.set_xticklabels(
        [str(c) for c in matrix.columns],
        rotation=0 if len(x) <= 14 else 45,
        ha="center" if len(x) <= 14 else "right",
    )
    ax.set_xlabel("period offset" if str(matrix.columns.name) == "period_offset" else "calendar period")
    ax.set_ylabel("retention" if ratio else "active users")
    if ratio:
        ax.yaxis.set_major_formatter(lambda v, _: f"{v * 100:.0f}%")
        ax.set_ylim(bottom=0)
    else:
        ax.set_ylim(bottom=0)

    ax.grid(axis="y", color=_GRID, linewidth=0.8)
    ax.set_axisbelow(True)

    legend = ax.legend(
        title="cohort",
        frameon=False,
        fontsize=8,
        title_fontsize=9,
        loc="upper right" if str(matrix.columns.name) != "period_offset" else "best",
    )
    if legend:
        for text in legend.get_texts():
            text.set_color(_INK)
        legend.get_title().set_color(_MUTED)

    if title:
        ax.set_title(title, fontsize=12, pad=12)
    _style_axes(ax)
    ax.figure.tight_layout()
    return ax
