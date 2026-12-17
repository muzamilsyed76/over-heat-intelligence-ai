"""python scripts/restore.py <backup.db>   (stop the app first)"""
import os, sys, shutil, tempfile; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from app import create_app
from app.database import backup
if len(sys.argv) != 2 or not os.path.isfile(sys.argv[1]):
    sys.exit("Usage: python scripts/restore.py <backup.db>")
with tempfile.TemporaryDirectory() as tmp:
    working = shutil.copy(sys.argv[1], os.path.join(tmp, "restore.db"))  # the original is not modified
    try:
        safety = backup.restore(working, create_app().config["DB_PATH"], config.BACKUP_DIR)
    except ValueError as e:
        sys.exit(str(e))
print("Restored. Previous data saved as", safety)
