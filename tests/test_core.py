"""Tests for the cohort computation engine.

The fixture below is small enough to verify every cell by hand:

user  events (dates)
----  -------------------------------
a     2024-01-05, 2024-02-10, 2024-03-15
b     2024-01-20, 2024-03-01
c     2024-02-02, 2024-02-25           (two events, same month)
d     2024-02-14
e     2024-03-30

Monthly cohorts:
  2024-01: {a, b}   -> +0: 2, +1: 1 (a), +2: 2 (a, b)
  2024-02: {c, d}   -> +0: 2, +1: 0
  2024-03: {e}      -> +0: 1
Last observed period is 2024-03.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
import pytest

from cohort_vis.core import assign_cohorts, cohort_matrix, cohort_sizes


@pytest.fixture()
def events() -> pd.DataFrame:
    rows = [
        ("a", "2024-01-05"),
        ("a", "2024-02-10"),
        ("a", "2024-03-15"),
        ("b", "2024-01-20"),
        ("b", "2024-03-01"),
        ("c", "2024-02-02"),
        ("c", "2024-02-25"),
        ("d", "2024-02-14"),
        ("e", "2024-03-30"),
    ]
    return pd.DataFrame(rows, columns=["user_id", "event_time"])


class TestAssignCohorts:
    def test_first_period_wins(self, events):
        cohorts = assign_cohorts(events)
        assert str(cohorts["a"]) == "2024-01"
        assert str(cohorts["b"]) == "2024-01"
        assert str(cohorts["c"]) == "2024-02"
        assert str(cohorts["e"]) == "2024-03"

    def test_order_of_rows_is_irrelevant(self, events):
        shuffled = events.sample(frac=1.0, random_state=7)
        assert assign_cohorts(events).equals(assign_cohorts(shuffled))

    def test_sizes(self, events):
        sizes = cohort_sizes(events)
        assert sizes.tolist() == [2, 2, 1]

    def test_custom_column_names(self, events):
        renamed = events.rename(columns={"user_id": "uid", "event_time": "ts"})
        cohorts = assign_cohorts(renamed, user_col="uid", time_col="ts")
        assert len(cohorts) == 5

    def test_missing_column_raises(self, events):
        with pytest.raises(KeyError, match="nope"):
            assign_cohorts(events, user_col="nope")

    def test_empty_frame_raises(self):
        empty = pd.DataFrame(columns=["user_id", "event_time"])
        with pytest.raises(ValueError, match="empty"):
            assign_cohorts(empty)

    @pytest.mark.parametrize(
        "rows",
        [
            [("a", None)],
            [("a", "2024-01-01"), ("b", None)],
        ],
        ids=["all-missing", "partially-missing"],
    )
    def test_missing_timestamps_raise_clear_error(self, rows):
        events = pd.DataFrame(rows, columns=["user_id", "event_time"])
        with pytest.raises(ValueError, match="time column 'event_time' contains missing values"):
            cohort_matrix(events)


class TestForwardFrequency:
    def test_cell_values(self, events):
        m = cohort_matrix(events, direction="forward", values="frequency")
        assert m.loc[pd.Period("2024-01", "M")].tolist()[:3] == [2, 1, 2]
        jan = pd.Period("2024-01", "M")
        feb = pd.Period("2024-02", "M")
        mar = pd.Period("2024-03", "M")
        assert m.loc[feb, "+0"] == 2
        assert m.loc[feb, "+1"] == 0  # observable but nobody returned
        assert m.loc[mar, "+0"] == 1
        assert m.loc[jan, "+2"] == 2

    def test_upper_left_triangle(self, events):
        """Forward-looking: rows fill from the left; the NaN region is the
        lower-right, so the filled shape is the upper-left triangle."""
        m = cohort_matrix(events, direction="forward", values="frequency")
        assert list(m.columns) == ["+0", "+1", "+2"]
        feb = pd.Period("2024-02", "M")
        mar = pd.Period("2024-03", "M")
        assert math.isnan(m.loc[feb, "+2"])
        assert math.isnan(m.loc[mar, "+1"])
        assert math.isnan(m.loc[mar, "+2"])
        # exactly 3 unobservable cells in a 3x3 with 3 consecutive cohorts
        assert int(m.isna().to_numpy().sum()) == 3
        # every row is a prefix: finite cells all precede NaN cells
        for _, row in m.iterrows():
            finite = np.isfinite(row.to_numpy(dtype=float))
            assert not (~finite[:-1] & finite[1:]).any()

    def test_zero_vs_nan_distinction(self, events):
        m = cohort_matrix(events, direction="forward", values="frequency")
        feb = pd.Period("2024-02", "M")
        assert m.loc[feb, "+1"] == 0  # past, empty -> 0
        assert math.isnan(m.loc[feb, "+2"])  # future -> NaN


class TestForwardRatio:
    def test_first_cell_is_one(self, events):
        m = cohort_matrix(events, direction="forward", values="ratio")
        assert (m["+0"] == 1.0).all()

    def test_ratios(self, events):
        m = cohort_matrix(events, direction="forward", values="ratio")
        jan = pd.Period("2024-01", "M")
        assert m.loc[jan, "+1"] == pytest.approx(0.5)
        assert m.loc[jan, "+2"] == pytest.approx(1.0)

    def test_nan_cells_stay_nan(self, events):
        m = cohort_matrix(events, direction="forward", values="ratio")
        mar = pd.Period("2024-03", "M")
        assert math.isnan(m.loc[mar, "+1"])


class TestBackwardLooking:
    def test_columns_are_calendar_periods(self, events):
        m = cohort_matrix(events, direction="backward", values="frequency")
        assert [str(c) for c in m.columns] == ["2024-01", "2024-02", "2024-03"]

    def test_upper_right_triangle(self, events):
        """Backward-looking: a cohort has no cells before its birth period,
        so the NaN region is the lower-left and the filled shape is the
        upper-right triangle."""
        m = cohort_matrix(events, direction="backward", values="frequency")
        jan = pd.Period("2024-01", "M")
        feb = pd.Period("2024-02", "M")
        mar = pd.Period("2024-03", "M")
        assert math.isnan(m.loc[feb, jan])
        assert math.isnan(m.loc[mar, jan])
        assert math.isnan(m.loc[mar, feb])
        assert int(m.isna().to_numpy().sum()) == 3
        # every row is a suffix: NaN cells all precede finite cells
        for _, row in m.iterrows():
            finite = np.isfinite(row.to_numpy(dtype=float))
            assert not (finite[:-1] & ~finite[1:]).any()

    def test_values_match_forward(self, events):
        """Cell (c, p) backward == cell (c, p - c) forward."""
        fwd = cohort_matrix(events, direction="forward", values="frequency")
        bwd = cohort_matrix(events, direction="backward", values="frequency")
        for cohort in bwd.index:
            for period in bwd.columns:
                if period < cohort:
                    continue
                offset = (period - cohort).n
                assert bwd.loc[cohort, period] == fwd.loc[cohort, f"+{offset}"]

    def test_backward_ratio_birth_cell_is_one(self, events):
        m = cohort_matrix(events, direction="backward", values="ratio")
        for cohort in m.index:
            assert m.loc[cohort, cohort] == pytest.approx(1.0)


class TestFrequenciesAndEdges:
    def test_weekly(self, events):
        m = cohort_matrix(events, freq="W", values="frequency")
        assert m.columns.name == "period_offset"
        assert (m["+0"] > 0).all()

    def test_daily(self, events):
        m = cohort_matrix(events, freq="D", values="frequency")
        assert m.loc[pd.Period("2024-01-05", "D"), "+0"] == 1

    def test_quarterly_single_cohort(self, events):
        m = cohort_matrix(events, freq="Q", values="frequency")
        assert m.shape == (1, 1)
        assert m.iloc[0, 0] == 5

    def test_gap_cohort_periods_are_skipped_as_cohorts(self):
        """A period in which nobody was acquired is not a cohort row, but
        still appears as a calendar column in backward mode."""
        events = pd.DataFrame(
            [
                ("a", "2024-01-01"),
                ("a", "2024-02-01"),
                ("b", "2024-03-01"),
            ],
            columns=["user_id", "event_time"],
        )
        fwd = cohort_matrix(events, values="frequency")
        assert [str(i) for i in fwd.index] == ["2024-01", "2024-03"]
        bwd = cohort_matrix(events, direction="backward", values="frequency")
        assert [str(c) for c in bwd.columns] == ["2024-01", "2024-02", "2024-03"]
        assert bwd.loc[pd.Period("2024-01", "M"), pd.Period("2024-02", "M")] == 1
        assert bwd.loc[pd.Period("2024-01", "M"), pd.Period("2024-03", "M")] == 0

    def test_duplicate_events_count_once(self):
        events = pd.DataFrame(
            [("a", "2024-01-01")] * 5 + [("a", "2024-02-01")] * 3,
            columns=["user_id", "event_time"],
        )
        m = cohort_matrix(events, values="frequency")
        assert m.loc[pd.Period("2024-01", "M")].tolist() == [1, 1]

    def test_month_boundaries(self):
        """23:59 on the last day of a month belongs to that month."""
        events = pd.DataFrame(
            [
                ("a", "2024-01-31 23:59:59"),
                ("a", "2024-02-01 00:00:00"),
            ],
            columns=["user_id", "event_time"],
        )
        m = cohort_matrix(events, values="frequency")
        assert str(m.index[0]) == "2024-01"
        assert m.loc[pd.Period("2024-01", "M"), "+1"] == 1

    def test_invalid_direction(self, events):
        with pytest.raises(ValueError, match="direction"):
            cohort_matrix(events, direction="sideways")

    def test_invalid_values(self, events):
        with pytest.raises(ValueError, match="values"):
            cohort_matrix(events, values="percent")

    def test_matrix_records_value_type(self, events):
        assert cohort_matrix(events, values="frequency").attrs["values"] == "frequency"
        assert cohort_matrix(events, values="ratio").attrs["values"] == "ratio"

    def test_unparseable_dates_raise(self):
        events = pd.DataFrame([("a", "not a date")], columns=["user_id", "event_time"])
        with pytest.raises((ValueError, pd.errors.ParserError)):
            cohort_matrix(events)

    def test_datetime_input_accepted(self, events):
        events = events.assign(event_time=pd.to_datetime(events["event_time"]))
        m = cohort_matrix(events, values="frequency")
        assert m.shape == (3, 3)
