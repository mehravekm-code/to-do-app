"""برنامه مدیریت وظایف (Todo App) - فاز دوم مهندسی نرم‌افزار."""
import os
import secrets
import sqlite3
from datetime import datetime
from pathlib import Path

from flask import Flask, flash, g, redirect, render_template, request, url_for

from migrations import migrate

TITLE_MAX = 100
DESCRIPTION_MAX = 500
STATUS_PENDING = "pending"
STATUS_DONE = "done"
PRIORITIES = ("Low", "Medium", "High")
DEFAULT_PRIORITY = "Medium"

SCHEMA = """
CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    created_at TEXT NOT NULL
);
"""


def validate_task(title, description, priority=DEFAULT_PRIORITY):
    """Return a Persian validation message, or None when input is valid."""
    title = (title or "").strip()
    description = (description or "").strip()
    if not title:
        return "عنوان نمی‌تواند خالی باشد."
    if not any(ch.isalnum() for ch in title):
        return "عنوان باید حداقل یک حرف یا عدد داشته باشد."
    if len(title) > TITLE_MAX:
        return f"عنوان نباید بیشتر از {TITLE_MAX} نویسه باشد."
    if len(description) > DESCRIPTION_MAX:
        return f"توضیحات نباید بیشتر از {DESCRIPTION_MAX} نویسه باشد."
    if priority not in PRIORITIES:
        return "اولویت انتخاب‌شده معتبر نیست."
    return None


def create_app(db_path=None, test_config=None):
    app = Flask(__name__)
    default_db = Path(app.root_path) / "tasks.db"
    configured_db = db_path or os.environ.get("TODO_DATABASE") or default_db
    app.config.update(
        DATABASE=str(configured_db),
        # In production, set SECRET_KEY in the environment. A random fallback
        # avoids shipping a known, hard-coded signing key.
        SECRET_KEY=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
        DEBUG=False,
        TESTING=False,
    )
    if test_config:
        app.config.update(test_config)

    def get_db():
        if "db" not in g:
            database_path = app.config["DATABASE"]
            if database_path != ":memory:":
                Path(database_path).parent.mkdir(parents=True, exist_ok=True)
            g.db = sqlite3.connect(database_path, timeout=10)
            g.db.row_factory = sqlite3.Row
            g.db.execute("PRAGMA foreign_keys = ON")
            g.db.execute("PRAGMA busy_timeout = 10000")
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    with app.app_context():
        get_db().executescript(SCHEMA)
        get_db().commit()
        migrate(get_db(), app.config["DATABASE"])

    def fetch_tasks():
        return get_db().execute(
            "SELECT id, title, description, status, priority, created_at "
            "FROM tasks ORDER BY id DESC"
        ).fetchall()

    @app.get("/")
    def index():
        return render_template(
            "index.html", tasks=fetch_tasks(), error=None,
            title="", description="", edit_task=None,
        )

    @app.post("/tasks")
    def add_task():
        title = request.form.get("title", "")
        description = request.form.get("description", "")
        priority = request.form.get("priority", DEFAULT_PRIORITY)
        error = validate_task(title, description, priority)
        if error:
            return render_template(
                "index.html", tasks=fetch_tasks(), error=error,
                title=title, description=description, priority=priority,
                edit_task=None,
            ), 400
        get_db().execute(
            "INSERT INTO tasks (title, description, status, priority, created_at) "
            "VALUES (?, ?, ?, ?, ?)",
            (title.strip(), description.strip(), STATUS_PENDING, priority,
             datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
        )
        get_db().commit()
        flash("وظیفه با موفقیت ثبت شد.", "success")
        return redirect(url_for("index"))

    @app.route("/tasks/<int:task_id>/edit", methods=["GET", "POST"])
    def edit_task(task_id):
        db = get_db()
        task = db.execute("SELECT * FROM tasks WHERE id = ?", (task_id,)).fetchone()
        if task is None:
            flash("وظیفه موردنظر وجود ندارد.", "error")
            return redirect(url_for("index")), 404
        if request.method == "GET":
            return render_template(
                "index.html", tasks=fetch_tasks(), error=None,
                title="", description="", edit_task=task,
            )
        title = request.form.get("title", "")
        description = request.form.get("description", "")
        # اگر فیلد اولویت ارسال نشده باشد، اولویت فعلی حفظ می‌شود.
        priority = request.form.get("priority", task["priority"])
        error = validate_task(title, description, priority)
        if error:
            return render_template(
                "index.html", tasks=fetch_tasks(), error=error,
                title=title, description=description, priority=priority,
                edit_task=task,
            ), 400
        db.execute(
            "UPDATE tasks SET title = ?, description = ?, priority = ? WHERE id = ?",
            (title.strip(), description.strip(), priority, task_id),
        )
        db.commit()
        flash("وظیفه با موفقیت ویرایش شد.", "success")
        return redirect(url_for("index"))

    @app.post("/tasks/<int:task_id>/toggle")
    def toggle_status(task_id):
        db = get_db()
        task = db.execute(
            "SELECT status FROM tasks WHERE id = ?", (task_id,)
        ).fetchone()
        if task is None:
            flash("وظیفه موردنظر وجود ندارد.", "error")
            return redirect(url_for("index")), 404
        new_status = STATUS_DONE if task["status"] == STATUS_PENDING else STATUS_PENDING
        db.execute("UPDATE tasks SET status = ? WHERE id = ?", (new_status, task_id))
        db.commit()
        flash("وضعیت وظیفه تغییر کرد.", "success")
        return redirect(url_for("index"))

    @app.post("/tasks/<int:task_id>/delete")
    def delete_task(task_id):
        db = get_db()
        cursor = db.execute("DELETE FROM tasks WHERE id = ?", (task_id,))
        db.commit()
        if cursor.rowcount == 0:
            flash("وظیفه موردنظر وجود ندارد.", "error")
            return redirect(url_for("index")), 404
        flash("وظیفه حذف شد.", "success")
        return redirect(url_for("index"))

    return app


app = create_app()

if __name__ == "__main__":
    # Debug mode is deliberately disabled for the submitted application.
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", "5000")), debug=False)
