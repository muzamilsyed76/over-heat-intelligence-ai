import os

ROOT = os.path.dirname(os.path.abspath(__file__))
VERSION = "0.7.0"
HOST = "127.0.0.1"
PORT = int(os.environ.get("OVERHEAT_PORT", "5000"))
DB_PATH = os.environ.get("OVERHEAT_DB") or os.path.join(ROOT, "database", "overheat.db")
LEGACY_DB = os.path.join(ROOT, "overheat.db")  # location used by version 0.5
BACKUP_DIR = os.path.join(ROOT, "database", "backups")
LOG_DIR = os.path.join(ROOT, "logs")
MAX_UPLOAD = 5 * 1024 * 1024
MAX_RESTORE = 500 * 1024 * 1024
MAX_ROWS = 50000
PUBLIC_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
TRUSTED_HOSTS = ["127.0.0.1", "localhost"] + ([PUBLIC_HOST] if PUBLIC_HOST else [])
