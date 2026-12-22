from collections.abc import Iterator

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from cloudops_analytics_engine.models import LogRecord
from cloudops_analytics_engine.parsers.base import (
    LogParser,
    ParseResult,
)
from cloudops_analytics_engine.parsers.normalization import (
    normalize_record,
)


class APILogParser(LogParser):

    def __init__(
        self,
        url: str,
        *,
        connect_timeout: float = 3.0,
        read_timeout: float = 10.0,
        retries: int = 2,
    ) -> None:

        self.url = url
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.retries = retries

    def parse(self) -> ParseResult:

        result = ParseResult()

        result.records = self.iter_records(result)

        return result

    def iter_records(
        self,
        result: ParseResult,
    ) -> Iterator[LogRecord]:

        retry_policy = Retry(
            total=self.retries,
            connect=self.retries,
            read=self.retries,
            status=self.retries,
            backoff_factor=0.5,
            status_forcelist=(429, 500, 502, 503, 504),
            allowed_methods=frozenset({"GET"}),
            raise_on_status=False,
        )

        try:

            with requests.Session() as session:

                session.mount(
                    "http://",
                    HTTPAdapter(max_retries=retry_policy),
                )

                session.mount(
                    "https://",
                    HTTPAdapter(max_retries=retry_policy),
                )

                response = session.get(
                    self.url,
                    timeout=(
                        self.connect_timeout,
                        self.read_timeout,
                    ),
                )

                response.raise_for_status()

                payload = response.json()

        except requests.exceptions.JSONDecodeError:

            result.fatal_error = (
                "API response contains invalid JSON"
            )

            return

        except requests.RequestException as exc:

            result.fatal_error = f"API request failed: {exc}"

            return

        if not isinstance(payload, list):

            result.fatal_error = (
                "API response must contain a JSON array"
            )

            return

        for index, item in enumerate(payload, start=1):

            record = normalize_record(
                item,
                result,
                f"API record {index}",
            )

            if record is not None:
                yield record