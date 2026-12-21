from abc import ABC, abstractmethod
from dataclasses import dataclass, field

from cloudops_analytics_engine.models import LogRecord


@dataclass
class ParseResult:

    records: list[LogRecord] = field(default_factory=list)
    issues: list[str] = field(default_factory=list)
    fatal_error: str | None = None


class LogParser(ABC):

    @abstractmethod
    def parse(self) -> ParseResult:

        raise NotImplementedError


class InMemoryLogParser(LogParser):

    def __init__(self, records: list[LogRecord]) -> None:

        self.records = records

    def parse(self) -> ParseResult:

        return ParseResult(records=list(self.records))