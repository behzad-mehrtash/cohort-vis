---
name: cohort-vis
description: >-
  Cohort retention analysis from a raw event log. Use when the user provides
  (or points at) an events table/CSV with a user id and an event timestamp and
  asks for cohort analysis, retention heatmaps, retention curves, churn/repeat
  behavior over time, or "how well do we keep users". Computes the cohort
  matrix (forward- or backward-looking, counts or percentages) with the
  cohort-vis Python package and renders annotated heatmaps and line charts.
license: MIT
---

# cohort-vis skill

You orchestrate and explain; the `cohort-vis` package computes. Never
calculate cohort numbers yourself — the package's period math is tested
(month boundaries, zero-vs-missing cells, duplicate events). Your job is
mapping the user's data and question onto the right flags, then explaining
the result in plain language.

## Setup (once per environment)

```bash
pip install "git+https://github.com/behzad-mehrtash/cohort-vis.git"
```

From a repo checkout, install with `pip install /path/to/cohort-vis`.

## Workflow

1. **Inspect the data first.** Read the CSV header (and a few rows). Find the
   user id column and the timestamp column. If they aren't obviously named,
   ask the user rather than guessing. Pass them with `--user-col` / `--time-col`.

2. **Choose the analysis with the user.** Three decisions, each with a default:
   - `--freq` — cohort granularity: `M` (monthly, default), `W`, `D`, `Q`.
     Pick based on the data's time span: months of data → `W` or `M`; years → `M` or `Q`.
   - `--values` — `ratio` (retention %, default; comparable across cohorts of
     different sizes) or `frequency` (absolute distinct-user counts).
   - `--direction` — `forward` (default; columns are periods since acquisition
     `+0, +1, …`, cohorts directly comparable, upper-left triangle) or
     `backward` (columns are calendar periods; shows seasonality and cohort
     mix, upper-right triangle).

3. **Run the CLI.**

   ```bash
   cohort-vis heatmap events.csv -o heatmap.png --freq M --values ratio --direction forward
   cohort-vis lines   events.csv -o lines.png   --freq M --values ratio
   cohort-vis matrix  events.csv -o matrix.csv  --values frequency   # raw numbers
   ```

   Non-zero exit means a usage problem; the stderr message says which column
   or value was wrong — fix and re-run.

4. **Show the chart and explain it.** Cover, briefly:
   - rows = cohorts (period of each user's first event), oldest at top;
   - forward: column `+k` = k periods after acquisition; the `+0` column is
     100% by definition when `--values ratio`;
   - blank cells are the future (not yet observable) — that's the triangle;
     a **0** cell is different: it was observable and nobody returned;
   - read **down a column** to compare cohorts at the same age (are newer
     cohorts retaining better?); read **across a row** to see one cohort decay.

5. **Offer the natural follow-ups:** the other direction, the other values
   mode, a different frequency, or the raw matrix CSV for their own analysis.

## In notebooks (when the user wants code, not files)

```python
from cohort_vis import cohort_matrix, plot_heatmap, plot_lines
m = cohort_matrix(events_df, user_col="user_id", time_col="event_time",
                  freq="M", direction="forward", values="ratio")
plot_heatmap(m, title="Monthly retention")
```

`cohort_matrix` returns a plain DataFrame — hand it to the user's own code freely.

## Pitfalls

- Don't mean-impute or fill the NaN triangle — it is meaning, not missingness.
- If every cohort has exactly one row/period, the chosen `--freq` is too
  coarse for the data's span; step down (Q→M→W→D).
- Very recent cohorts have few observed periods; warn the user before reading
  trends off one or two data points.
- Large files are fine (the engine is pandas), but plots with >30 cohorts get
  crowded — suggest a coarser frequency or the line chart with many-cohort
  mode (it auto-switches to a recency-shaded ramp).
