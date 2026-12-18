import os
import sys

PROJECT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PROJECT_DIR, "src"))

import config
from backup import backup

BACKUP_DIR = os.path.join(PROJECT_DIR, "deployment", "backups")

path = backup(config.DATA_DIR, BACKUP_DIR)

print("Daily backup completed:", path)
