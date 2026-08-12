"""Generate a realistic synthetic event log for the README examples.

Simulates 9 monthly signup cohorts with decaying retention plus some
noise, so the heatmap has a believable gradient.

Run from the repo root:

    python examples/generate_sample_data.py
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).parent


def generate(seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows: list[tuple[str, str]] = []
    months = pd.period_range("2024-01", "2024-09", freq="M")

    for i, cohort in enumerate(months):
        n_users = int(rng.integers(60, 140))
        base_retention = rng.uniform(0.45, 0.62)
        for u in range(n_users):
            uid = f"{cohort}-{u:04d}"
            first_day = int(rng.integers(1, 28))
            rows.append((uid, f"{cohort}-{first_day:02d}"))
            # subsequent months: geometric-ish decay with noise
            p = base_retention
            for later in months[i + 1 :]:
                if rng.random() < p:
                    day = int(rng.integers(1, 28))
                    rows.append((uid, f"{later}-{day:02d}"))
                p *= rng.uniform(0.75, 0.95)

    events = pd.DataFrame(rows, columns=["user_id", "event_time"])
    return events.sample(frac=1.0, random_state=seed).reset_index(drop=True)


if __name__ == "__main__":
    events = generate()
    out = HERE / "sample_events.csv"
    events.to_csv(out, index=False)
    print(f"wrote {len(events)} events for {events['user_id'].nunique()} users to {out}")
