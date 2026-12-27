"""آزمون سازگاری با داده‌های نسخه v1.0.0."""
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing

from app import create_app

# ساختار دقیق جدول در v1.0.0
V1_SCHEMA = """
CREATE TABLE tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL
);
"""
OLD_ROWS = [
    (1, "وظیفه قدیمی اول", "توضیح اول", "pending", "2026-11-07 13:36:04"),
    (5, "وظیفه قدیمی دوم", "", "done", "2026-12-14 20:49:48"),
]
COLUMNS = "id, title, description, status, created_at"


class MigrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "old.db")
        with closing(sqlite3.connect(self.db_path)) as db, db:
            db.executescript(V1_SCHEMA)
            db.executemany("INSERT INTO tasks VALUES (?, ?, ?, ?, ?)", OLD_ROWS)

    def tearDown(self):
        self.tmp.cleanup()

    def query(self, sql, path=None):
        with closing(sqlite3.connect(path or self.db_path)) as db:
            return db.execute(sql).fetchall()

    def upgrade(self):
        return create_app(self.db_path, {"TESTING": True})

    def test_old_tasks_are_preserved(self):
        self.upgrade()
        self.assertEqual(self.query(f"SELECT {COLUMNS} FROM tasks ORDER BY id"), OLD_ROWS)

    def test_old_tasks_get_medium_priority(self):
        self.upgrade()
        self.assertEqual(
            self.query("SELECT priority FROM tasks ORDER BY id"), [("Medium",), ("Medium",)]
        )

    def test_migration_can_run_twice(self):
        self.upgrade()
        self.query("SELECT 1")
        self.upgrade()
        self.assertEqual(self.query("SELECT COUNT(*) FROM tasks"), [(2,)])
        self.assertEqual(self.query("PRAGMA user_version"), [(2,)])

    def test_backup_keeps_original_data(self):
        self.upgrade()
        backup = self.db_path + ".v1.0.0.bak"
        self.assertTrue(os.path.exists(backup))
        self.assertEqual(self.query("SELECT * FROM tasks ORDER BY id", backup), OLD_ROWS)

    def test_database_rejects_unknown_priority(self):
        self.upgrade()
        with self.assertRaises(sqlite3.IntegrityError):
            self.query("UPDATE tasks SET priority = 'Urgent'")


if __name__ == "__main__":
    unittest.main(verbosity=2)
