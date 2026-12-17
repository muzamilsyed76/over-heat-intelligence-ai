"""python scripts/backup.py            saves a copy in database/backups"""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from app import create_app
from app.database import backup
print("Saved", backup.make_backup(create_app().config["DB_PATH"], config.BACKUP_DIR))
