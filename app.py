"""Start the local server: python app.py"""
import logging
import socket
import sys
from logging.handlers import RotatingFileHandler

import os
import config


def main():
    os.makedirs(config.LOG_DIR, exist_ok=True)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        handlers=[logging.StreamHandler(),
                                  RotatingFileHandler(os.path.join(config.LOG_DIR, "overheat.log"), maxBytes=1_000_000, backupCount=2)])
    url = f"http://{config.HOST}:{config.PORT}"
    with socket.socket() as s:
        s.settimeout(1)
        if s.connect_ex((config.HOST, config.PORT)) == 0:
            logging.error("Port %s is already in use. Close the other program, or set OVERHEAT_PORT=5001 and run again.", config.PORT)
            return 1
    try:
        from app import create_app
        application = create_app()
        logging.info("Database ready: %s", application.config["DB_PATH"])
        logging.info("Open %s in your browser. Press Ctrl+C to stop.", url)
        application.run(host=config.HOST, port=config.PORT)
    except Exception:
        logging.exception("Startup failed. Details are above and in logs/overheat.log")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
