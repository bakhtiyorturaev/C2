import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)


LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,

    # 📌 Log formatlari
    "formatters": {
        "verbose": {
            "format": "[{asctime}] [{levelname}] {name} | {message}",
            "style": "{",
        },
        "simple": {
            "format": "[{levelname}] {message}",
            "style": "{",
        },
    },

    # 📌 Log yozish joylari
    "handlers": {
        # Console (development)
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },

        # Umumiy log file
        "file": {
            "class": "logging.FileHandler",
            "filename": LOG_DIR / "app.log",
            "formatter": "verbose",
            "level": "INFO",
        },

        # Error log alohida
        "error_file": {
            "class": "logging.FileHandler",
            "filename": LOG_DIR / "errors.log",
            "formatter": "verbose",
            "level": "ERROR",
        },

        # Audit log (C2 tizim uchun muhim)
        "audit_file": {
            "class": "logging.FileHandler",
            "filename": LOG_DIR / "audit.log",
            "formatter": "verbose",
            "level": "INFO",
        },
    },

    # 📌 Loggerlar
    "loggers": {
        # Django loglari
        "django": {
            "handlers": ["console", "file", "error_file"],
            "level": "INFO",
            "propagate": True,
        },

        # Bizning asosiy app loglari
        "apps": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },

        # Monitoring loglari
        "monitoring": {
            "handlers": ["console", "file"],
            "level": "INFO",
            "propagate": False,
        },

        # Audit log (buyruq, warning, bloklash)
        "audit": {
            "handlers": ["audit_file"],
            "level": "INFO",
            "propagate": False,
        },
    },
}