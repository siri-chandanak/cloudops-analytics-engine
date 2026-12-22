import json

import pytest

from cloudops_analytics_engine.cli import main
from cloudops_analytics_engine.config import Settings


def test_cli_report(
    tmp_path,
    monkeypatch,
    capsys,
    sample_payload,
):

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CLOUDOPS_LOG_LEVEL", "INFO")
    monkeypatch.setenv("CLOUDOPS_API_RETRIES", "2")
    monkeypatch.setenv("CLOUDOPS_API_CONNECT_TIMEOUT", "3")
    monkeypatch.setenv("CLOUDOPS_API_READ_TIMEOUT", "10")
    monkeypatch.setenv("CLOUDOPS_OUTPUT_DIR", "output")

    source = tmp_path / "sample.json"

    source.write_text(
        json.dumps(sample_payload),
        encoding="utf-8",
    )

    output_dir = tmp_path / "results"

    exit_code = main(
        [
            str(source),
            "--analytics",
            "--save-report",
            "--output-dir",
            str(output_dir),
        ]
    )

    captured = capsys.readouterr()

    assert exit_code == 0
    assert "Total requests: 2" in captured.out

    report_path = output_dir / "reports" / "summary.txt"

    assert report_path.exists()

    assert "P95: 908.50 ms" in report_path.read_text(encoding="utf-8")


def test_cli_invalid_latency():

    with pytest.raises(SystemExit) as exc:
        main(
            [
                "sample.csv",
                "--min-latency",
                "-10",
            ]
        )

    assert exc.value.code == 2


def test_invalid_environment_configuration(
    tmp_path,
    monkeypatch,
):

    monkeypatch.chdir(tmp_path)

    monkeypatch.setenv(
        "CLOUDOPS_API_RETRIES",
        "-1",
    )

    with pytest.raises(ValueError):
        Settings.from_env()
