import re
import logging

from typing import Literal

from graphcrawl_ai.utils.log_utils import safe_url

class SafeUrlFormatter(logging.Formatter):
    def format(self, record):
        message = super().format(record)
        clean_message = re.sub(r"""https?://[^\s"']+""", lambda match: safe_url(match.group()), message)
        return clean_message

def configure_logging(
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
) -> None:
    root_logger = logging.getLogger()
    root_logger.setLevel(level=level)

    root_handler = logging.StreamHandler()
    root_handler.setLevel(level=level)

    root_handler.setFormatter(
            SafeUrlFormatter(
                "%(levelname)s | %(asctime)s | %(name)s | %(message)s",
                datefmt='%Y-%m-%d %H:%M:%S %z'
            )
        )
    root_logger.handlers.clear()
    root_logger.addHandler(root_handler)

    external_lib_logger_name = [
        "httpx",
        "httpcore",
        "instructor",
        "LiteLLM",
        "asyncio"
    ]
    for logger_name in external_lib_logger_name:
        logging.getLogger(logger_name).setLevel(logging.WARNING)
        logging.getLogger(logger_name).handlers.clear()
