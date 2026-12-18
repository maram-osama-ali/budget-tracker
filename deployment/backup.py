
import csv
import os
import shutil
from datetime import datetime


def backup(source_dir, backup_dir):
    """Create a backup copy of all CSV data files."""

    if not os.path.exists(source_dir):
        raise FileNotFoundError("Source directory does not exist.")

    os.makedirs(backup_dir, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_path = os.path.join(backup_dir, timestamp)

    os.makedirs(backup_path)

    for file_name in os.listdir(source_dir):
        source_file = os.path.join(source_dir, file_name)

        if os.path.isfile(source_file) and file_name.endswith(".csv"):
            shutil.copy2(
                source_file,
                os.path.join(backup_path, file_name)
            )

    return backup_path


def restore(backup_path, target_dir):
    """Restore CSV data files from a backup."""

    if not os.path.exists(backup_path):
        raise FileNotFoundError("Backup directory does not exist.")

    os.makedirs(target_dir, exist_ok=True)

    for file_name in os.listdir(backup_path):
        backup_file = os.path.join(backup_path, file_name)

        if os.path.isfile(backup_file) and file_name.endswith(".csv"):
            shutil.copy2(
                backup_file,
                os.path.join(target_dir, file_name)
            )

    return True
