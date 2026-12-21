from abc import ABC, abstractmethod
from collections.abc import Iterable
from dataclasses import dataclass, field

from cloudops_analytics_engine.models import LogRecord


@dataclass
class ParseResult:

    records: Iterable[LogRecord] = field(default_factory=tuple)
    issues: list[str] = field(default_factory=list)
    rejected_records: int = 0
    fatal_error: str | None = None

    def reject(self, message: str) -> None:

        self.rejected_records += 1

        if len(self.issues) < 20:
            self.issues.append(message)


class LogParser(ABC):

    @abstractmethod
    def parse(self) -> ParseResult:

        raise NotImplementedError


class InMemoryLogParser(LogParser):

    def __init__(self, records: list[LogRecord]) -> None:

        self.records = records

    def parse(self) -> ParseResult:

        return ParseResult(records=iter(self.records))