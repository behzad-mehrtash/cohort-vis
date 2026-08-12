# Contributing to cohort-vis

Thanks for your interest! Contributions of all sizes are welcome.

## Getting started

```bash
git clone https://github.com/behzad-mehrtash/cohort-vis
cd cohort-vis
uv venv
uv pip install -e ".[dev]"
.venv/bin/pytest
```

## Guidelines

- Every behavior change needs a test. The cohort period math is the heart of
  this library, so `tests/test_core.py` has hand-verified fixtures — follow
  that style: small event logs where every cell can be checked by hand.
- Run `ruff check src tests examples` and `ruff format --check src tests examples`
  before opening a PR.
- Keep the dependency footprint at NumPy + pandas + matplotlib. New required
  dependencies need a very good reason.

## Good first issues

- Add a `--cmap` CLI option for custom heatmap ramps.
- Add cohort-size side labels to the heatmap (an extra column with N per cohort).
- Support anchored weekly frequencies (`W-MON`, ...) in the CLI help text and docs.

## Reporting bugs

Open an issue with a minimal event log CSV (a few rows is usually enough)
plus the command or code you ran and what you expected.
