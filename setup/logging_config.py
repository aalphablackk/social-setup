from pathlib import Path


def build_logging_config(base_dir, *, vercel=False):
    """Build logging handlers that respect Vercel's read-only function filesystem."""
    handlers = {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "verbose",
        },
    }
    application_handlers = ["console"]

    if not vercel:
        log_dir = Path(base_dir) / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        handlers["file"] = {
            "class": "logging.handlers.RotatingFileHandler",
            "filename": str(log_dir / "workbeam.log"),
            "maxBytes": 5 * 1024 * 1024,
            "backupCount": 3,
            "encoding": "utf-8",
            "formatter": "verbose",
        }
        application_handlers.append("file")

    return {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "verbose": {
                "format": "{asctime} {levelname} {name}: {message}",
                "style": "{",
            },
        },
        "handlers": handlers,
        "loggers": {
            "research.services.run": {
                "handlers": application_handlers,
                "level": "INFO",
                "propagate": False,
            },
            "ai_providers.services": {
                "handlers": application_handlers,
                "level": "INFO",
                "propagate": False,
            },
        },
    }
