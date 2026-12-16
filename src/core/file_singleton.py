"""Singleton Pattern: one shared FileManager for all CSV reading and writing.

Only repositories use this class. Controllers must never open CSV files.
Every file lives in config.DATA_DIR and is named by its entity,
for example FileManager().read_all("incomes") reads data/incomes.csv.
"""
import csv
import os
import threading

import config


class FileManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._lock = threading.Lock()
        return cls._instance

    # ---------- helpers ----------
    def _path(self, name):
        return os.path.join(config.DATA_DIR, f"{name}.csv")

    def get_fieldnames(self, name):
        """Column names from the header row of the file."""
        path = self._path(name)
        if not os.path.exists(path):
            raise FileNotFoundError(
                f"{path} not found. Run 'python init_data.py' first."
            )
        with open(path, newline="", encoding="utf-8") as f:
            return next(csv.reader(f), [])

    # ---------- read ----------
    def read_all(self, name):
        """All rows as a list of dicts (every value is a string)."""
        path = self._path(name)
        if not os.path.exists(path):
            return []
        with open(path, newline="", encoding="utf-8") as f:
            return list(csv.DictReader(f))

    def find_by_id(self, name, id_field, id_value):
        for row in self.read_all(name):
            if row[id_field] == str(id_value):
                return row
        return None

    # ---------- write ----------
    def write_all(self, name, rows):
        """Replace the whole file with rows, keeping the header."""
        fieldnames = self.get_fieldnames(name)
        with self._lock:
            with open(self._path(name), "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for row in rows:
                    writer.writerow({k: row.get(k, "") for k in fieldnames})

    def next_id(self, name, id_field):
        ids = [int(r[id_field]) for r in self.read_all(name) if r.get(id_field)]
        return max(ids, default=0) + 1

    def insert(self, name, id_field, row):
        """Add a row with an automatic id and return that id."""
        fieldnames = self.get_fieldnames(name)
        with self._lock:
            new_id = self.next_id(name, id_field)
            row = dict(row)
            row[id_field] = new_id
            path = self._path(name)
            with open(path, "rb") as f:
                content = f.read()
            with open(path, "a", newline="", encoding="utf-8") as f:
                if content and not content.endswith(b"\n"):
                    f.write("\r\n")
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writerow({k: row.get(k, "") for k in fieldnames})
        return new_id

    def update(self, name, id_field, id_value, changes):
        """Change some columns of one row. Returns True if the row was found."""
        rows = self.read_all(name)
        found = False
        for row in rows:
            if row[id_field] == str(id_value):
                row.update({k: v for k, v in changes.items() if k != id_field})
                found = True
        if found:
            self.write_all(name, rows)
        return found

    def delete(self, name, id_field, id_value):
        """Remove one row for good. Returns True if the row was found."""
        rows = self.read_all(name)
        kept = [r for r in rows if r[id_field] != str(id_value)]
        if len(kept) == len(rows):
            return False
        self.write_all(name, kept)
        return True
