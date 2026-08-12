from __future__ import annotations

import pandas as pd
import pytest

from cohort_vis.cli import main


@pytest.fixture()
def events_csv(tmp_path):
    rows = [
        ("a", "2024-01-05"),
        ("a", "2024-02-10"),
        ("b", "2024-01-20"),
        ("c", "2024-02-02"),
    ]
    path = tmp_path / "events.csv"
    pd.DataFrame(rows, columns=["user_id", "event_time"]).to_csv(path, index=False)
    return path


class TestCli:
    def test_matrix_command(self, events_csv, tmp_path, capsys):
        out = tmp_path / "matrix.csv"
        code = main(["matrix", str(events_csv), "-o", str(out), "--values", "frequency"])
        assert code == 0
        written = pd.read_csv(out, index_col=0)
        assert written.loc["2024-01", "+0"] == 2
        assert "wrote" in capsys.readouterr().out

    def test_heatmap_command(self, events_csv, tmp_path):
        out = tmp_path / "heatmap.png"
        code = main(["heatmap", str(events_csv), "-o", str(out)])
        assert code == 0
        assert out.stat().st_size > 0

    def test_lines_command_backward(self, events_csv, tmp_path):
        out = tmp_path / "lines.png"
        code = main(
            [
                "lines",
                str(events_csv),
                "-o",
                str(out),
                "--direction",
                "backward",
                "--values",
                "frequency",
                "--freq",
                "W",
            ]
        )
        assert code == 0
        assert out.stat().st_size > 0

    def test_custom_columns(self, tmp_path):
        path = tmp_path / "e.csv"
        pd.DataFrame([("x", "2024-01-01")], columns=["uid", "ts"]).to_csv(path, index=False)
        out = tmp_path / "m.csv"
        code = main(["matrix", str(path), "-o", str(out), "--user-col", "uid", "--time-col", "ts"])
        assert code == 0

    def test_missing_file(self, tmp_path, capsys):
        code = main(["matrix", str(tmp_path / "nope.csv"), "-o", str(tmp_path / "m.csv")])
        assert code == 2
        assert "not found" in capsys.readouterr().err

    def test_bad_column(self, events_csv, tmp_path, capsys):
        code = main(["matrix", str(events_csv), "-o", str(tmp_path / "m.csv"), "--user-col", "nope"])
        assert code == 2
        assert "nope" in capsys.readouterr().err

    def test_missing_timestamp(self, tmp_path, capsys):
        path = tmp_path / "missing-time.csv"
        pd.DataFrame(
            [("a", "2024-01-01"), ("b", None)],
            columns=["user_id", "event_time"],
        ).to_csv(path, index=False)
        code = main(["matrix", str(path), "-o", str(tmp_path / "m.csv")])
        assert code == 2
        assert "time column 'event_time' contains missing values" in capsys.readouterr().err

    def test_no_annotate_flag(self, events_csv, tmp_path):
        out = tmp_path / "h.png"
        code = main(["heatmap", str(events_csv), "-o", str(out), "--no-annotate"])
        assert code == 0

    def test_requires_subcommand(self):
        with pytest.raises(SystemExit):
            main([])
