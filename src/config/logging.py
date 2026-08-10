import logging

from src.api.middleware.request_id import get_current_request_id


class RequestContextFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        request_id = record.__dict__.get("request_id")

        if not isinstance(request_id, str) or not request_id:
            record.__dict__["request_id"] = get_current_request_id()

        return True


def configure_logging(level: str = "INFO") -> None:
    log_level = getattr(
        logging,
        level.upper(),
        logging.INFO,
    )

    handler = logging.StreamHandler()

    formatter = logging.Formatter(
        "%(asctime)s | "
        "%(levelname)s | "
        "%(name)s | "
        "request_id=%(request_id)s | "
        "%(message)s"
    )

    handler.setFormatter(formatter)
    handler.addFilter(RequestContextFilter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.setLevel(log_level)
    root_logger.addHandler(handler)