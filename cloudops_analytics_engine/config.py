import math
import os

from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv


@dataclass(frozen=True)
class Settings:

    log_level: str = "INFO"
    output_dir: Path = Path("output")
    api_connect_timeout: float = 3.0
    api_read_timeout: float = 10.0
    api_retries: int = 2

    @classmethod
    def from_env(cls) -> "Settings":

        load_dotenv(
            dotenv_path=Path.cwd() / ".env",
            override=False,
        )

        log_level = os.getenv(
            "CLOUDOPS_LOG_LEVEL",
            "INFO",
        ).upper()

        if log_level not in {
            "DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"
        }:

            raise ValueError("Invalid CLOUDOPS_LOG_LEVEL")

        try:

            connect_timeout = float(
                os.getenv("CLOUDOPS_API_CONNECT_TIMEOUT", "3")
            )

            read_timeout = float(
                os.getenv("CLOUDOPS_API_READ_TIMEOUT", "10")
            )

            retries = int(
                os.getenv("CLOUDOPS_API_RETRIES", "2")
            )

        except ValueError as exc:

            raise ValueError(
                "Invalid numeric API configuration"
            ) from exc

        if (
            not math.isfinite(connect_timeout)
            or not math.isfinite(read_timeout)
            or connect_timeout <= 0
            or read_timeout <= 0
        ):

            raise ValueError("API timeouts must be finite and positive")

        if not 0 <= retries <= 10:

            raise ValueError("API retries must be between 0 and 10")

        output_dir = os.getenv(
            "CLOUDOPS_OUTPUT_DIR",
            "output",
        ).strip()

        if not output_dir:

            raise ValueError("Output directory cannot be empty")

        return cls(
            log_level=log_level,
            output_dir=Path(output_dir),
            api_connect_timeout=connect_timeout,
            api_read_timeout=read_timeout,
            api_retries=retries,
        )