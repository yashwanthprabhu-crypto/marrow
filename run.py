import os
import logging

from dotenv import load_dotenv

from app import create_app
from app.config import Settings

load_dotenv()

logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO").upper(), logging.INFO),
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

flask_app = create_app(Settings.from_env())


if __name__ == "__main__":
    settings = flask_app.config["SETTINGS"]
    debug = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    flask_app.run(host="0.0.0.0", port=settings.port, debug=debug)

