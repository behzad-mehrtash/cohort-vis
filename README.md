# cohort-vis

[![CI](https://github.com/behzad-mehrtash/cohort-vis/actions/workflows/ci.yml/badge.svg)](https://github.com/behzad-mehrtash/cohort-vis/actions/workflows/ci.yml)

**Cohort retention matrices, heatmaps and line charts from a raw event log — in one line.**

Turning an events table (`user_id, event_time`) into the classic cohort retention triangle is a rite of passage that everyone re-implements, and the period-boundary math is easy to get subtly wrong. `cohort-vis` does it once, correctly, with tests — and renders it beautifully by default.

- **Forward- or backward-looking** matrices: track cohorts by *periods since acquisition* (the classic upper-left triangle, filled left→right) or by *calendar period* (an upper-right triangle, filled right→left).
- **Frequency or ratio** values: raw counts of distinct active users, or retention percentages relative to cohort size.
- **Heatmap and line chart** renderers with careful default styling — plus the raw matrix as a DataFrame or CSV when you want to take over.
- Zero configuration, a small dependency footprint (NumPy, pandas, matplotlib), and works as a library **and** a CLI.

## What it looks like

The same event log can answer different questions depending on whether cohorts
are aligned by age (`forward`) or shown against real calendar periods
(`backward`), and whether cells contain retention ratios or active-user counts.

<table>
  <tr>
    <td width="50%"><strong>Forward · retention ratio</strong><br><img src="docs/images/forward-ratio.png" alt="Forward-looking cohort retention ratio heatmap"></td>
    <td width="50%"><strong>Forward · active users</strong><br><img src="docs/images/forward-frequency.png" alt="Forward-looking active-user frequency heatmap"></td>
  </tr>
  <tr>
    <td width="50%"><strong>Backward · activity ratio</strong><br><img src="docs/images/backward-ratio.png" alt="Backward-looking calendar activity ratio heatmap"></td>
    <td width="50%"><strong>Backward · active users</strong><br><img src="docs/images/backward-frequency.png" alt="Backward-looking calendar active-user frequency heatmap"></td>
  </tr>
</table>

The matrix can also be rendered as comparable cohort curves:

![Retention curves grouped by acquisition cohort](docs/images/retention-lines.png)

## Quickstart

Until a PyPI release is available, install directly from GitHub:

```bash
pip install "git+https://github.com/behzad-mehrtash/cohort-vis.git"
# or, for the CLI only:
pipx install "git+https://github.com/behzad-mehrtash/cohort-vis.git"
```

```bash
# annotated retention heatmap, monthly cohorts
cohort-vis heatmap events.csv -o retention.png

# one retention curve per cohort
cohort-vis lines events.csv -o curves.png

# the raw matrix as CSV, weekly cohorts, absolute user counts
cohort-vis matrix events.csv -o matrix.csv --freq W --values frequency
```

Your CSV just needs a user id column and a timestamp column (defaults: `user_id`, `event_time`; override with `--user-col` / `--time-col`).

## Library usage

```python
import pandas as pd
from cohort_vis import cohort_matrix, plot_heatmap, plot_lines

events = pd.read_csv("events.csv")

# retention ratios, cohorts tracked forward from acquisition
m = cohort_matrix(events, freq="M", direction="forward", values="ratio")

ax = plot_heatmap(m, title="Monthly retention", value_format="ratio")
ax.figure.savefig("retention.png")

ax = plot_lines(m, value_format="ratio")
ax.figure.savefig("curves.png")
```

`cohort_matrix` returns a plain `pandas.DataFrame` (cohort periods as the index), so everything composes with your existing analysis code.

Both plotting functions accept `value_format="frequency"`, `"ratio"`, or
`"auto"` (the default). Matrices produced by `cohort_matrix` carry their value
type as metadata, so `"auto"` is reliable for normal use. Pass the format
explicitly when plotting an arbitrary DataFrame whose values could be
ambiguous—for example, a frequency matrix containing only `0` and `1`.

## The four matrix flavors

Every combination of `direction` × `values` is supported:

| | `values="frequency"` | `values="ratio"` |
|---|---|---|
| `direction="forward"` | distinct active users per cohort per **period offset** (+0, +1, …) | share of the cohort still active per period offset (`+0` is always 100%) |
| `direction="backward"` | distinct active users per cohort per **calendar period** | share of the cohort active in each calendar period |

**Forward-looking** answers *"how well do we retain users as they age?"* — every cohort starts at column `+0`, so curves are directly comparable. Newer cohorts have had less time to be observed, so the filled region is a triangle anchored at the **upper-left** of the rectangle, filled from left to right.

**Backward-looking** answers *"who makes up our activity in each calendar month?"* — columns are real months, so seasonality and cohort mix are visible. A cohort can't be active before it exists, so the filled region is a triangle anchored at the **upper-right**, filled from right to left.

```
forward-looking            backward-looking
      +0 +1 +2 +3                Jan Feb Mar Apr
Jan  [■][■][■][■]          Jan  [■] [■] [■] [■]
Feb  [■][■][■]             Feb      [■] [■] [■]
Mar  [■][■]                Mar          [■] [■]
Apr  [■]                   Apr              [■]
```

## How the cohort math works (and the pitfalls it avoids)

1. **Cohort assignment.** A user's cohort is the period (`D`/`W`/`M`/`Q`, any pandas period alias) of their *first* event in the log. Assignment is order-independent and duplicate-safe.
2. **Period arithmetic, not day-counting.** "One month later" means the next *calendar* period, computed with pandas `Period` arithmetic — a Jan 31 signup who returns Feb 1 counts as retained in `+1`, which day-based bucketing (`(t1 - t0).days // 30`) silently gets wrong.
3. **Zero ≠ missing.** A period in the past where nobody from the cohort showed up is `0`. A period the cohort hasn't reached yet is `NaN` — and stays blank in the heatmap. That blank region is exactly the forward/backward triangle.
4. **Distinct users, not events.** Ten events from one user in a month count once. Frequency cells are `nunique(user)`, and ratios divide by cohort size, so the `+0` / birth-period cell of a ratio matrix is exactly `1.0`.

### Data-completeness requirement

The input must cover its final period completely. For example, a monthly
analysis should not end midway through its final month: the current version
treats the period containing the last event as observable, so partial periods
can make recent retention look artificially low. Trim an incomplete final
period before analysis or wait until it closes.

### v0.1 weekly scope

`freq="W"` uses pandas calendar-week periods (Sunday-ending by default, or an
anchored alias such as `W-MON`). Product-relative seven-day windows measured
from each user's exact acquisition timestamp are not supported in v0.1.

## CLI reference

```
cohort-vis {heatmap,lines,matrix} EVENTS_CSV -o OUTPUT [options]

  --user-col NAME     user id column          (default: user_id)
  --time-col NAME     timestamp column        (default: event_time)
  --freq ALIAS        D, W, M, Q, ...         (default: M)
  --values {ratio,frequency}                  (default: ratio)
  --direction {forward,backward}              (default: forward)
  --title TEXT        chart title
  --no-annotate       heatmap only: hide in-cell values
```

Output format follows the file extension (`.png`, `.svg`, `.pdf` — anything matplotlib supports; `matrix` writes CSV).

<details>
<summary>Watch the CLI workflow</summary>

![cohort-vis terminal demo](docs/demo.gif)

</details>

## Try it on sample data

```bash
python examples/generate_sample_data.py
cohort-vis heatmap examples/sample_events.csv -o heatmap.png
cohort-vis lines   examples/sample_events.csv -o lines.png --direction backward
```

The checked-in README gallery is reproducible too:

```bash
.venv/bin/python examples/generate_readme_assets.py
```

## Use it as an LLM skill

This repo doubles as an **agent skill**: `skill/cohort-vis/SKILL.md` teaches an LLM agent (Claude Code, Claude Desktop/Cowork, Codex, or any agent supporting the SKILL.md convention) when to reach for cohort analysis, how to map a user's CSV onto the right flags, and how to explain the resulting triangle to a non-analyst. The agent orchestrates and explains; this package computes — so the numbers are never hallucinated.

Install the skill:

```bash
# Claude Code (personal skills)
cp -r skill/cohort-vis ~/.claude/skills/

# a project's shared skills
cp -r skill/cohort-vis /path/to/project/.claude/skills/

# Codex-style agents that read skills from a skills directory
cp -r skill/cohort-vis ~/.codex/skills/
```

For Claude Desktop / Cowork, zip the folder (`cd skill && zip -r cohort-vis-skill.zip cohort-vis`) and upload it under Settings → Capabilities → Skills. Then a user can drop an events CSV into the chat and say *"build my retention heatmap"*.

Both audiences use the same engine: analysts import the library or call the CLI; agent users get the identical, tested math through the skill.

## Development

```bash
uv venv
uv pip install -e ".[dev]"

.venv/bin/pytest
.venv/bin/ruff check src tests examples
.venv/bin/ruff format --check src tests examples
.venv/bin/python -m build
.venv/bin/twine check dist/*
```

The period-offset logic is the tricky part of any cohort implementation, so that's where the tests are densest — month boundaries, gap cohorts, zero-vs-NaN semantics, and forward/backward consistency are all covered.

## License

MIT — see [LICENSE](LICENSE).
