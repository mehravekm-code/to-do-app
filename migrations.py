"""مهاجرت ساختار پایگاه داده.

نسخه ساختار در PRAGMA user_version نگهداری می‌شود:
  0  ساختار v1.0.0 (بدون ستون priority)
  2  ساختار v1.1.0 (دارای ستون priority)
"""
import sqlite3
from pathlib import Path

SCHEMA_VERSION = 2

ADD_PRIORITY = (
    "ALTER TABLE tasks ADD COLUMN priority TEXT NOT NULL DEFAULT 'Medium' "
    "CHECK (priority IN ('Low', 'Medium', 'High'))"
)


def _has_column(db, table, column):
    return any(row[1] == column for row in db.execute(f"PRAGMA table_info({table})"))


def _backup(db, db_path):
    """پیش از تغییر ساختار، یک نسخه پشتیبان کنار پایگاه داده بساز."""
    target = Path(f"{db_path}.v1.0.0.bak")
    if target.exists():
        return
    copy = sqlite3.connect(target)
    try:
        db.backup(copy)
    finally:
        copy.close()


def migrate(db, db_path):
    """ساختار را به آخرین نسخه برسان. اجرای چندباره آن بی‌خطر است."""
    if _has_column(db, "tasks", "priority"):
        return
    has_data = db.execute("SELECT 1 FROM tasks LIMIT 1").fetchone() is not None
    if has_data and str(db_path) != ":memory:":
        _backup(db, db_path)
    # قفل نوشتن تا دو پردازه هم‌زمان ستون را دوبار اضافه نکنند.
    db.execute("BEGIN IMMEDIATE")
    try:
        if not _has_column(db, "tasks", "priority"):
            db.execute(ADD_PRIORITY)
            db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        db.commit()
    except Exception:
        db.rollback()
        raise
