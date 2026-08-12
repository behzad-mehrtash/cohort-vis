from __future__ import annotations

import subprocess
import sys


def test_base_import_does_not_eagerly_import_matplotlib():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "import sys; import cohort_vis; print('matplotlib' in sys.modules)",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    assert result.stdout.strip() == "False"


def test_top_level_plotting_export_remains_available():
    from cohort_vis import plot_heatmap

    assert callable(plot_heatmap)
