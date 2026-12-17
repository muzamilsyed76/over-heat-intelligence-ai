"""Create or upgrade the database."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from app import create_app
print("Database ready:", create_app().config["DB_PATH"])
