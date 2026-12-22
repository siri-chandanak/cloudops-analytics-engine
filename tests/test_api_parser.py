import json

import pytest
import requests

from cloudops_analytics_engine.parsers.api_parser import APILogParser


def test_api_success(monkeypatch, sample_payload):

    def fake_get(self, url, timeout):

        assert timeout == (3.0, 10.0)

        assert self.get_adapter(url).max_retries.total == 2

        response = requests.Response()

        response.status_code = 200
        response.url = url
        response.encoding = "utf-8"
        response.headers["Content-Type"] = "application/json"

        response._content = json.dumps(
            sample_payload
        ).encode("utf-8")

        return response

    monkeypatch.setattr(
        requests.Session,
        "get",
        fake_get,
    )

    parser = APILogParser("http://localhost:8000/telemetry")

    result = parser.parse()

    assert len(list(result.records)) == 2
    assert result.rejected_records == 1
    assert result.fatal_error is None


@pytest.mark.parametrize("status_code", [404, 503])
def test_api_http_error(monkeypatch, status_code):

    def fake_get(self, url, timeout):

        response = requests.Response()

        response.status_code = status_code
        response.url = url
        response._content = b"{}"

        return response

    monkeypatch.setattr(
        requests.Session,
        "get",
        fake_get,
    )

    result = APILogParser(
        "http://localhost:8000/telemetry"
    ).parse()

    assert list(result.records) == []
    assert result.fatal_error is not None


def test_api_timeout(monkeypatch):

    def fake_get(self, url, timeout):

        raise requests.Timeout("Simulated API timeout")

    monkeypatch.setattr(
        requests.Session,
        "get",
        fake_get,
    )

    result = APILogParser(
        "http://localhost:8000/telemetry"
    ).parse()

    assert list(result.records) == []
    assert "timeout" in result.fatal_error.lower()