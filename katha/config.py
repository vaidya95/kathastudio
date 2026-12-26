import json
import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path

HOME = Path(os.environ.get("KATHA_HOME") or Path.home() / "Katha AI Studio")


class JsonFormatter(logging.Formatter):
    def format(self, record):
        return json.dumps(dict(time=self.formatTime(record), level=record.levelname,
                               event=record.getMessage()))


def setup():
    HOME.mkdir(parents=True, exist_ok=True)
    handler = RotatingFileHandler(HOME / "studio.log", maxBytes=500000, backupCount=2)
    handler.setFormatter(JsonFormatter())
    logging.basicConfig(level=logging.INFO, handlers=[handler])
