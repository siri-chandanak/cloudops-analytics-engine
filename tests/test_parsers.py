import csv
import json

import pytest

from cloudops_analytics_engine.parsers.file_parsers import (
    create_parser,
    TEXT_FIELDS,
)


@pytest.mark.parametrize(
    "extension",
    [".csv", ".json", ".jsonl", ".txt"],
)
def test_file_parsers(tmp_path, sample_payload, extension):

    path = tmp_path / f"sample{extension}"

    if extension == ".csv":

        with path.open(
            "w",
            encoding="utf-8",
            newline="",
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=TEXT_FIELDS,
            )

            writer.writeheader()
            writer.writerows(sample_payload)

    elif extension == ".json":

        path.write_text(
            json.dumps(sample_payload),
            encoding="utf-8",
        )

    elif extension == ".jsonl":

        path.write_text(
            "\n".join(
                json.dumps(row)
                for row in sample_payload
            ) + "\n",
            encoding="utf-8",
        )

    else:

        lines = []

        for row in sample_payload:

            values = [
                "" if row[field] is None else str(row[field])
                for field in TEXT_FIELDS
            ]

            lines.append("|".join(values))

        path.write_text(
            "\n".join(lines) + "\n",
            encoding="utf-8",
        )

    result = create_parser(path).parse()

    records = list(result.records)

    assert len(records) == 2
    assert result.rejected_records == 1
    assert result.fatal_error is None


def test_missing_file(tmp_path):

    result = create_parser(
        tmp_path / "missing.csv"
    ).parse()

    assert list(result.records) == []
    assert result.fatal_error is not None


def test_unsupported_extension(tmp_path):

    with pytest.raises(ValueError, match="Unsupported"):

        create_parser(tmp_path / "sample.xml")


def test_malformed_json(tmp_path):

    path = tmp_path / "broken.json"

    path.write_text(
        '{"invalid":',
        encoding="utf-8",
    )

    result = create_parser(path).parse()

    assert list(result.records) == []
    assert result.fatal_error is not None


def test_jsonl_recovers_from_corrupt_line(
    tmp_path,
    sample_payload,
):

    path = tmp_path / "sample.jsonl"

    content = (
        json.dumps(sample_payload[0])
        + "\nINVALID_JSON\n"
        + json.dumps(sample_payload[1])
        + "\n"
    )

    path.write_text(content, encoding="utf-8")

    result = create_parser(path).parse()

    assert len(list(result.records)) == 2
    assert result.rejected_records == 1
    assert result.fatal_error is None


def test_rejection_message_limit(tmp_path):

    path = tmp_path / "corrupt.jsonl"

    path.write_text(
        "INVALID_JSON\n" * 25,
        encoding="utf-8",
    )

    result = create_parser(path).parse()

    assert list(result.records) == []
    assert result.rejected_records == 25
    assert len(result.issues) == 20