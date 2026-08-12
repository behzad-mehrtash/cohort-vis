from __future__ import annotations

import matplotlib

matplotlib.use("Agg")

import numpy as np
import pandas as pd
import pytest
from matplotlib import pyplot as plt

from cohort_vis.core import cohort_matrix
from cohort_vis.plotting import CATEGORICAL, plot_heatmap, plot_lines


@pytest.fixture()
def events() -> pd.DataFrame:
    rng = np.random.default_rng(42)
    rows = []
    for month in range(1, 7):
        for u in range(30):
            uid = f"m{month}-u{u}"
            rows.append((uid, f"2024-{month:02d}-15"))
            for later in range(month + 1, 7):
                if rng.random() < 0.5:
                    rows.append((uid, f"2024-{later:02d}-10"))
    return pd.DataFrame(rows, columns=["user_id", "event_time"])


@pytest.fixture(autouse=True)
def _close_figures():
    yield
    plt.close("all")


class TestHeatmap:
    @pytest.mark.parametrize("direction", ["forward", "backward"])
    @pytest.mark.parametrize("values", ["frequency", "ratio"])
    def test_renders_and_saves(self, events, tmp_path, direction, values):
        m = cohort_matrix(events, direction=direction, values=values)
        ax = plot_heatmap(m, title="test")
        out = tmp_path / f"{direction}-{values}.png"
        ax.figure.savefig(out)
        assert out.stat().st_size > 0

    def test_annotations_present(self, events):
        m = cohort_matrix(events, values="ratio")
        ax = plot_heatmap(m, annotate=True)
        texts = [t.get_text() for t in ax.texts]
        assert "100%" in texts  # the +0 column of a ratio matrix
        finite_cells = int(np.isfinite(m.to_numpy(dtype=float)).sum())
        assert len(texts) == finite_cells

    def test_no_annotations_when_disabled(self, events):
        m = cohort_matrix(events, values="ratio")
        ax = plot_heatmap(m, annotate=False)
        assert len(ax.texts) == 0

    def test_frequency_annotations_are_counts(self, events):
        m = cohort_matrix(events, values="frequency")
        ax = plot_heatmap(m)
        assert "30" in [t.get_text() for t in ax.texts]

    @pytest.mark.parametrize("value", [0, 1])
    def test_explicit_frequency_format_for_zero_and_one(self, value):
        matrix = pd.DataFrame([[value]], index=["2024-01"], columns=["+0"])
        ax = plot_heatmap(matrix, value_format="frequency")
        assert [text.get_text() for text in ax.texts] == [str(value)]

    def test_frequency_metadata_avoids_percentage_heuristic(self):
        events = pd.DataFrame([("a", "2024-01-01")], columns=["user_id", "event_time"])
        matrix = cohort_matrix(events, values="frequency")
        ax = plot_heatmap(matrix)
        assert [text.get_text() for text in ax.texts] == ["1"]

    def test_invalid_value_format_raises(self, events):
        matrix = cohort_matrix(events)
        with pytest.raises(ValueError, match="value_format"):
            plot_heatmap(matrix, value_format="percent")

    def test_oldest_cohort_on_top(self, events):
        m = cohort_matrix(events)
        ax = plot_heatmap(m)
        y0, y1 = ax.get_ylim()
        assert y0 > y1  # inverted axis

    def test_empty_matrix_raises(self):
        with pytest.raises(ValueError, match="empty"):
            plot_heatmap(pd.DataFrame())


class TestLines:
    def test_categorical_colors_for_few_cohorts(self, events):
        m = cohort_matrix(events, values="ratio")
        ax = plot_lines(m)
        lines = ax.get_lines()
        assert len(lines) == len(m.index)
        assert lines[0].get_color() == CATEGORICAL[0]
        assert ax.get_legend() is not None
        assert len(ax.get_legend().get_texts()) == len(m.index)

    def test_sequential_fallback_for_many_cohorts(self):
        rows = [(f"m{m}-u{u}", f"2024-{m:02d}-01") for m in range(1, 13) for u in range(3)]
        events = pd.DataFrame(rows, columns=["user_id", "event_time"])
        matrix = cohort_matrix(events, values="ratio")
        ax = plot_lines(matrix)
        assert len(ax.get_lines()) == 12
        # only first + last cohort labeled
        assert len(ax.get_legend().get_texts()) == 2

    def test_saves(self, events, tmp_path):
        m = cohort_matrix(events, direction="backward", values="frequency")
        ax = plot_lines(m, title="backward lines")
        out = tmp_path / "lines.png"
        ax.figure.savefig(out)
        assert out.stat().st_size > 0

    def test_ratio_axis_formatting(self, events):
        m = cohort_matrix(events, values="ratio")
        ax = plot_lines(m)
        ax.figure.canvas.draw()
        labels = [t.get_text() for t in ax.get_yticklabels()]
        assert any(label.endswith("%") for label in labels)

    def test_frequency_axis_formatting_for_one_user(self):
        matrix = pd.DataFrame([[1]], index=["2024-01"], columns=["+0"])
        ax = plot_lines(matrix, value_format="frequency")
        ax.figure.canvas.draw()
        assert not any(label.get_text().endswith("%") for label in ax.get_yticklabels())

    def test_empty_matrix_raises(self):
        with pytest.raises(ValueError, match="empty"):
            plot_lines(pd.DataFrame())
