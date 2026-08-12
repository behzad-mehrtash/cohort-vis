"""Core cohort computation logic.

Terminology
-----------
cohort
    The period (day / week / month / quarter) in which a user was first
    seen in the event log.
forward-looking matrix
    Rows are cohorts, columns are *period offsets* since acquisition
    (+0, +1, +2, ...).  Because newer cohorts have had less time to be
    observed, the filled region is a triangle anchored at the upper-left
    of the rectangle, filled from left to right.
backward-looking matrix
    Rows are cohorts, columns are *calendar periods*.  Every cohort can
    only have activity from its birth period onward, so the filled
    region is a triangle anchored at the upper-right of the rectangle,
    filled from right to left.
frequency vs. ratio
    ``values="frequency"`` fills cells with the number of distinct
    active users; ``values="ratio"`` divides each row by its cohort size
    so cells hold retention fractions in ``[0, 1]``.

Cells that are *observable but empty* (the cohort existed, the period has
already happened, nobody came back) are ``0``.  Cells that are *not yet
observable* (the future) are ``NaN`` — this is what draws the triangle.
"""

from __future__ import annotations

from collections.abc import Iterable

import pandas as pd

VALID_DIRECTIONS = ("forward", "backward")
VALID_VALUES = ("frequency", "ratio")
#: Period aliases accepted for ``freq`` (pandas offset aliases).
COMMON_FREQS = ("D", "W", "M", "Q", "Y")

__all__ = [
    "assign_cohorts",
    "cohort_matrix",
    "cohort_sizes",
    "VALID_DIRECTIONS",
    "VALID_VALUES",
]


def _to_periods(events: pd.DataFrame, user_col: str, time_col: str, freq: str) -> pd.DataFrame:
    """Return a frame with ``user`` and ``period`` (pandas Period) columns."""
    if user_col not in events.columns:
        raise KeyError(f"user column {user_col!r} not found in events (columns: {list(events.columns)})")
    if time_col not in events.columns:
        raise KeyError(f"time column {time_col!r} not found in events (columns: {list(events.columns)})")

    out = pd.DataFrame(
        {
            "user": events[user_col].to_numpy(),
            "ts": pd.to_datetime(events[time_col], errors="raise"),
        }
    )
    if out["user"].isna().any():
        raise ValueError(f"user column {user_col!r} contains missing values")
    if out.empty:
        raise ValueError("events frame is empty")
    if out["ts"].isna().any():
        raise ValueError(f"time column {time_col!r} contains missing values")
    out["period"] = out["ts"].dt.to_period(freq)
    return out


def assign_cohorts(
    events: pd.DataFrame,
    *,
    user_col: str = "user_id",
    time_col: str = "event_time",
    freq: str = "M",
) -> pd.Series:
    """Map each user to their cohort (the period of their first event).

    Returns a Series indexed by user id whose values are
    ``pd.Period`` objects at frequency ``freq``.
    """
    frame = _to_periods(events, user_col, time_col, freq)
    cohorts = frame.groupby("user", sort=True)["period"].min()
    cohorts.index.name = user_col
    cohorts.name = "cohort"
    return cohorts


def cohort_sizes(
    events: pd.DataFrame,
    *,
    user_col: str = "user_id",
    time_col: str = "event_time",
    freq: str = "M",
) -> pd.Series:
    """Number of distinct users acquired in each cohort period."""
    cohorts = assign_cohorts(events, user_col=user_col, time_col=time_col, freq=freq)
    sizes = cohorts.value_counts().sort_index()
    sizes.index.name = "cohort"
    sizes.name = "size"
    return sizes


def _full_period_range(periods: Iterable[pd.Period]) -> pd.PeriodIndex:
    idx = pd.PeriodIndex(list(periods))
    return pd.period_range(idx.min(), idx.max(), freq=idx.freqstr)


def cohort_matrix(
    events: pd.DataFrame,
    *,
    user_col: str = "user_id",
    time_col: str = "event_time",
    freq: str = "M",
    direction: str = "forward",
    values: str = "frequency",
) -> pd.DataFrame:
    """Compute the cohort activity matrix from a raw event log.

    Parameters
    ----------
    events:
        DataFrame with (at least) a user id column and an event
        timestamp column.  One row per event; duplicates are fine.
    user_col, time_col:
        Column names in ``events``.
    freq:
        Pandas period alias: ``"D"``, ``"W"``, ``"M"``, ``"Q"``, ...
    direction:
        ``"forward"`` — columns are period offsets since acquisition
        (``+0, +1, ...``); the matrix is an upper-left triangle filled
        left→right.
        ``"backward"`` — columns are calendar periods; the matrix is an
        upper-right triangle filled right→left.
    values:
        ``"frequency"`` — distinct active users per cell.
        ``"ratio"`` — each row divided by its cohort size (cell values
        are fractions in ``[0, 1]``; the first observed cell of every
        cohort is exactly ``1.0``).

    Returns
    -------
    pd.DataFrame
        Rows indexed by cohort period (oldest first).  Unobservable
        cells are ``NaN``; observable-but-empty cells are ``0``.
    """
    if direction not in VALID_DIRECTIONS:
        raise ValueError(f"direction must be one of {VALID_DIRECTIONS}, got {direction!r}")
    if values not in VALID_VALUES:
        raise ValueError(f"values must be one of {VALID_VALUES}, got {values!r}")

    frame = _to_periods(events, user_col, time_col, freq)
    frame["cohort"] = frame.groupby("user")["period"].transform("min")

    last_period = frame["period"].max()
    all_periods = _full_period_range(frame["period"])
    all_cohorts = pd.PeriodIndex(sorted(frame["cohort"].unique()))

    active = (
        frame.drop_duplicates(subset=["user", "period"])
        .groupby(["cohort", "period"], sort=True)["user"]
        .nunique()
    )

    if direction == "forward":
        offsets = active.reset_index()
        offsets["offset"] = offsets.apply(lambda r: (r["period"] - r["cohort"]).n, axis=1)
        matrix = offsets.pivot_table(index="cohort", columns="offset", values="user", aggfunc="sum")
        max_offset = (last_period - all_cohorts.min()).n
        matrix = matrix.reindex(index=all_cohorts, columns=range(max_offset + 1))
        # A cell (cohort c, offset k) is observable iff c + k <= last_period.
        for cohort in matrix.index:
            observable = (last_period - cohort).n
            cols = [c for c in matrix.columns if c <= observable]
            matrix.loc[cohort, cols] = matrix.loc[cohort, cols].fillna(0)
        matrix.columns = [f"+{c}" for c in matrix.columns]
        matrix.columns.name = "period_offset"
    else:
        matrix = active.reset_index().pivot_table(
            index="cohort", columns="period", values="user", aggfunc="sum"
        )
        matrix = matrix.reindex(index=all_cohorts, columns=all_periods)
        # A cell (cohort c, calendar period p) is observable iff p >= c.
        for cohort in matrix.index:
            cols = [p for p in matrix.columns if p >= cohort]
            matrix.loc[cohort, cols] = matrix.loc[cohort, cols].fillna(0)
        matrix.columns.name = "period"

    matrix.index.name = "cohort"

    if values == "ratio":
        sizes = frame.groupby("cohort")["user"].nunique().reindex(all_cohorts)
        matrix = matrix.div(sizes, axis=0)

    # Plotters use this metadata when value_format="auto". Callers can
    # still override it explicitly when plotting an arbitrary DataFrame.
    matrix.attrs["values"] = values
    return matrix
