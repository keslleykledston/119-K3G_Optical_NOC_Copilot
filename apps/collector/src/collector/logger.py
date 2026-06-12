import logging

import structlog

from db.sanitize import sanitize_log_message


def _sanitize_processor(logger, method_name, event_dict):
    for key, value in list(event_dict.items()):
        if isinstance(value, str):
            event_dict[key] = sanitize_log_message(value)
    return event_dict


def setup_logger(level: str = "INFO") -> structlog.BoundLogger:
    logging.basicConfig(level=getattr(logging, level.upper(), logging.INFO))
    structlog.configure(
        processors=[
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.add_log_level,
            _sanitize_processor,
            structlog.processors.JSONRenderer(),
        ]
    )
    return structlog.get_logger(service="k3g-collector")
