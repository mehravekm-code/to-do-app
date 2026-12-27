
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing

from app import DESCRIPTION_MAX, TITLE_MAX, create_app


class TodoAppTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp.name, "test.db")
        self.app = create_app(self.db_path, {"TESTING": True})
        self.client = self.app.test_client()

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, title="Task", description="Desc"):
        return self.client.post("/tasks", data={"title": title, "description": description})

    def task_id(self):
        with closing(sqlite3.connect(self.db_path)) as db:
            row = db.execute("SELECT id FROM tasks ORDER BY id DESC LIMIT 1").fetchone()
        return row[0]

    def test_01_home_page_and_empty_list(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("هنوز وظیفه‌ای ثبت نشده است".encode(), response.data)

    def test_02_create_valid_task_and_default_status(self):
        response = self.add("Study Python", "Chapter one")
        self.assertEqual(response.status_code, 302)
        page = self.client.get("/")
        self.assertIn(b"Study Python", page.data)
        self.assertIn("انجام‌نشده".encode(), page.data)

    def test_03_equivalence_invalid_empty_title(self):
        self.assertEqual(self.add("", "description").status_code, 400)

    def test_04_equivalence_invalid_whitespace_title(self):
        self.assertEqual(self.add("   ", "description").status_code, 400)

    def test_05_equivalence_invalid_symbol_only_title(self):
        response = self.add(" !!! ", "description")
        self.assertEqual(response.status_code, 400)
        self.assertIn("حداقل یک حرف یا عدد".encode(), response.data)

    def test_06_equivalence_valid_title_with_unicode(self):
        self.assertEqual(self.add("خرید کتاب").status_code, 302)
        self.assertIn("خرید کتاب".encode(), self.client.get("/").data)

    def test_07_boundary_title_at_maximum_100(self):
        self.assertEqual(self.add("A" * TITLE_MAX).status_code, 302)

    def test_08_boundary_title_over_maximum_101(self):
        self.assertEqual(self.add("A" * (TITLE_MAX + 1)).status_code, 400)

    def test_09_boundary_description_at_maximum_500(self):
        self.assertEqual(self.add("Task", "D" * DESCRIPTION_MAX).status_code, 302)

    def test_10_boundary_description_over_maximum_501(self):
        self.assertEqual(self.add("Task", "D" * (DESCRIPTION_MAX + 1)).status_code, 400)

    def test_11_list_multiple_tasks_in_reverse_creation_order(self):
        self.add("First")
        self.add("Second")
        page = self.client.get("/").data
        self.assertLess(page.index(b"Second"), page.index(b"First"))

    def test_12_edit_existing_task(self):
        self.add("Old title", "Old description")
        task_id = self.task_id()
        self.assertEqual(self.client.get(f"/tasks/{task_id}/edit").status_code, 200)
        response = self.client.post(
            f"/tasks/{task_id}/edit",
            data={"title": "New title", "description": "New description"},
        )
        self.assertEqual(response.status_code, 302)
        page = self.client.get("/").data
        self.assertIn(b"New title", page)
        self.assertNotIn(b"Old title", page)

    def test_13_reject_invalid_edit_and_preserve_original(self):
        self.add("Original")
        task_id = self.task_id()
        response = self.client.post(
            f"/tasks/{task_id}/edit", data={"title": "  ", "description": ""}
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn(b"Original", self.client.get("/").data)

    def test_14_toggle_pending_to_done(self):
        self.add()
        self.assertEqual(self.client.post(f"/tasks/{self.task_id()}/toggle").status_code, 302)
        self.assertIn("انجام‌شده".encode(), self.client.get("/").data)

    def test_15_toggle_done_to_pending(self):
        self.add()
        task_id = self.task_id()
        self.client.post(f"/tasks/{task_id}/toggle")
        self.client.post(f"/tasks/{task_id}/toggle")
        self.assertIn("انجام‌نشده".encode(), self.client.get("/").data)

    def test_16_delete_existing_task(self):
        self.add("Delete me")
        response = self.client.post(f"/tasks/{self.task_id()}/delete")
        self.assertEqual(response.status_code, 302)
        self.assertNotIn(b"Delete me", self.client.get("/").data)

    def test_17_missing_task_operations_return_404(self):
        self.assertEqual(self.client.get("/tasks/999/edit").status_code, 404)
        self.assertEqual(self.client.post("/tasks/999/edit", data={"title": "X"}).status_code, 404)
        self.assertEqual(self.client.post("/tasks/999/toggle").status_code, 404)
        self.assertEqual(self.client.post("/tasks/999/delete").status_code, 404)

    def test_18_database_persistence_after_app_recreation(self):
        self.add("Persistent task")
        second_app = create_app(self.db_path, {"TESTING": True})
        response = second_app.test_client().get("/")
        self.assertIn(b"Persistent task", response.data)

    def test_19_html_is_escaped_in_task_title(self):
        self.add("<script>alert(1)</script>")
        page = self.client.get("/").data
        self.assertNotIn(b"<script>alert(1)</script>", page)
        self.assertIn(b"&lt;script&gt;", page)

    def test_20_mutation_routes_do_not_accept_get(self):
        self.assertEqual(self.client.get("/tasks").status_code, 405)
        self.add()
        task_id = self.task_id()
        self.assertEqual(self.client.get(f"/tasks/{task_id}/toggle").status_code, 405)
        self.assertEqual(self.client.get(f"/tasks/{task_id}/delete").status_code, 405)

    def test_21_application_debug_is_disabled_by_default(self):
        self.assertFalse(self.app.debug)
        self.assertTrue(self.app.config["SECRET_KEY"])
        self.assertNotEqual(self.app.config["SECRET_KEY"], "todo-app-development-key")

    def priority_of(self, task_id):
        with closing(sqlite3.connect(self.db_path)) as db:
            row = db.execute("SELECT priority FROM tasks WHERE id = ?", (task_id,)).fetchone()
        return row[0]

    def test_22_new_task_gets_default_medium_priority(self):
        form = self.client.get("/").data.decode()
        self.assertIn('<option value="Medium" selected>', form)
        self.assertEqual(self.add("Default priority").status_code, 302)
        self.assertEqual(self.priority_of(self.task_id()), "Medium")

    def test_23_create_with_each_priority(self):
        for priority in ("Low", "Medium", "High"):
            with self.subTest(priority=priority):
                response = self.client.post(
                    "/tasks", data={"title": priority, "priority": priority}
                )
                self.assertEqual(response.status_code, 302)
                self.assertEqual(self.priority_of(self.task_id()), priority)

    def test_24_reject_invalid_priority_on_create(self):
        for value in ("", "high", "Urgent"):
            with self.subTest(value=value):
                response = self.client.post("/tasks", data={"title": "X", "priority": value})
                self.assertEqual(response.status_code, 400)
        with closing(sqlite3.connect(self.db_path)) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM tasks").fetchone()[0], 0)

    def test_25_reject_invalid_priority_on_edit(self):
        self.add("Keep")
        task_id = self.task_id()
        response = self.client.post(
            f"/tasks/{task_id}/edit", data={"title": "Keep", "priority": "Urgent"}
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.priority_of(task_id), "Medium")

    def test_26_edit_without_priority_field_keeps_current_value(self):
        self.client.post("/tasks", data={"title": "Important", "priority": "High"})
        task_id = self.task_id()
        self.client.post(f"/tasks/{task_id}/edit", data={"title": "Renamed"})
        self.assertEqual(self.priority_of(task_id), "High")

    def test_27_edit_medium_to_high_is_saved_and_listed(self):
        self.add("Report")
        task_id = self.task_id()
        self.assertEqual(self.priority_of(task_id), "Medium")
        response = self.client.post(
            f"/tasks/{task_id}/edit",
            data={"title": "Report", "description": "Desc", "priority": "High"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(self.priority_of(task_id), "High")
        page = self.client.get("/").data.decode()
        task_list = page[page.index('<ul class="tasks">'):]
        self.assertIn("اولویت: زیاد (High)", task_list)
        self.assertNotIn("اولویت: متوسط (Medium)", task_list)

    def test_28_edit_form_preselects_current_priority(self):
        self.client.post("/tasks", data={"title": "Low one", "priority": "Low"})
        page = self.client.get(f"/tasks/{self.task_id()}/edit").data.decode()
        self.assertIn('<option value="Low" selected>', page)


if __name__ == "__main__":
    unittest.main(verbosity=2)
