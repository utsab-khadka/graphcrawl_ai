import re
import json
import logging

from typing import Literal

from graphcrawl_ai.utils.log_utils import safe_url


_TIMESTAMP_FORMAT = '%Y-%m-%d %H:%M:%S %z'

def redact_url_from_log_msg(msg: str) -> str:
    return re.sub(r"""https?://[^\s"']+""", lambda match: safe_url(match.group()), msg)


class TextFormatter(logging.Formatter):
    def format(self, record):
        log = (
            f"{record.levelname} | {self.formatTime(record, datefmt=_TIMESTAMP_FORMAT)} | "
            f"{record.name} | {redact_url_from_log_msg(record.getMessage())}"
        )
        if record.exc_info:
            clean_exc_text = redact_url_from_log_msg(
                self.formatException(record.exc_info)
            )
            log += "\n" + clean_exc_text

        return log

class JsonFormatter(logging.Formatter):
    def format(self, record):
        log = {
            "level": record.levelname,
            "log_timestamp": self.formatTime(record, datefmt=_TIMESTAMP_FORMAT),
            "logger_name": record.name,
            "message": redact_url_from_log_msg(record.getMessage())
        }
        if record.exc_info:
            clean_exc_text = redact_url_from_log_msg(
                self.formatException(record.exc_info)
            )
            log["exc_traceback"] = clean_exc_text

        return json.dumps(log)


def configure_logging(
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO",
    log_format: Literal["text", "json"] = "text"
) -> None:
    
    if log_format.lower() not in ["text", "json"]: raise ValueError(f"Unknown log format: '{log_format}'")

    root_logger = logging.getLogger()
    root_logger.setLevel(level=level.upper())

    root_handler = logging.StreamHandler()
    root_handler.setLevel(level=level.upper())

    match log_format.lower():
        case "text":
            root_handler.setFormatter(TextFormatter())
        case "json":
            root_handler.setFormatter(JsonFormatter())
    
    root_logger.handlers.clear()
    root_logger.addHandler(root_handler)

    external_lib_logger_name = [
        "httpx",
        "httpcore",
        "instructor",
        "LiteLLM",
        "LiteLLM.Info",
        "asyncio"
    ]
    for logger_name in external_lib_logger_name:
        logging.getLogger(logger_name).setLevel(logging.WARNING)
        logging.getLogger(logger_name).handlers.clear()
