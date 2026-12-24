import logging
import logging.config


def configure_logging(
    log_level: str = "INFO",
) -> None:
    logging.config.dictConfig(
        {
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "standard": {
                    "format": (
                        "%(asctime)s | %(levelname)s | "
                        "%(name)s | %(message)s"
                    ),
                },
            },
            "handlers": {
                "console": {
                    "class": "logging.StreamHandler",
                    "formatter": "standard",
                    "stream": "ext://sys.stdout",
                },
            },
            "root": {
                "level": log_level.upper(),
                "handlers": ["console"],
            },
        }
    )


def get_logger(
    service_name: str,
    module_name: str,
) -> logging.Logger:
    return logging.getLogger(
        f"djp.{service_name}.{module_name}"
    )
