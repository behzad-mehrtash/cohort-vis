"""cohort-vis — cohort retention matrices and charts from raw event logs."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .core import assign_cohorts, cohort_matrix, cohort_sizes

if TYPE_CHECKING:
    from .plotting import plot_heatmap, plot_lines

__version__ = "0.1.0"

__all__ = [
    "assign_cohorts",
    "cohort_matrix",
    "cohort_sizes",
    "plot_heatmap",
    "plot_lines",
    "__version__",
]


def __getattr__(name: str):
    """Load matplotlib-backed plotting helpers only when requested."""
    if name in {"plot_heatmap", "plot_lines"}:
        from .plotting import plot_heatmap, plot_lines

        plotting_exports = {
            "plot_heatmap": plot_heatmap,
            "plot_lines": plot_lines,
        }
        globals().update(plotting_exports)
        return plotting_exports[name]
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
