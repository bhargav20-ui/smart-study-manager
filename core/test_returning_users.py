from pathlib import Path
from django.contrib.auth.models import User
from django.core.exceptions import ImproperlyConfigured
from django.test import TestCase, Client
from config.storage import database


class ReturningUsers(TestCase):
    def setUp(self):
        self.password = "Strong!Sample8word"
        self.user = User.objects.create_user("StudyBuddy", "student@example.org", self.password)

    def test_fresh_browser_and_email(self):
        for identifier in ("StudyBuddy", " studybuddy ", " STUDENT@EXAMPLE.org "):
            client = Client()
            response = client.post("/login/?next=/add/", dict(username=identifier, password=self.password))
            self.assertRedirects(response, "/add/", fetch_redirect_response=False)
            self.assertEqual(int(client.session["_auth_user_id"]), self.user.pk)

    def test_remember_and_safe_redirect(self):
        response = self.client.post("/login/?next=https://example.org", dict(
            username="StudyBuddy", password=self.password, remember="yes"))
        self.assertRedirects(response, "/dashboard/", fetch_redirect_response=False)
        self.assertEqual(self.client.session.get_expiry_age(), 14 * 86400)

    def test_ambiguous_email(self):
        User.objects.create_user("Second", self.user.email, self.password)
        self.assertEqual(self.client.post("/login/", dict(username=self.user.email, password=self.password)).status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_throttle_all_aliases(self):
        for identifier in ["studybuddy", "STUDYBUDDY", self.user.email, "StudyBuddy", self.user.email]:
            self.client.post("/login/", {"username": identifier, "password": "incorrect"})
        response = self.client.post("/login/", {"username": self.user.email, "password": self.password})
        self.assertContains(response, "Too many unsuccessful attempts")

    def test_title(self):
        for page in ["/", "/login/", "/register/"]:
            self.assertContains(self.client.get(page), "Smart Study Manager")

    def test_render_configuration(self):
        for url in ["", "postgres://localhost/db", "postgres://u:p@host/db?sslmode=disable"]:
            with self.assertRaises(ImproperlyConfigured):
                database({"RENDER": "true", "DATABASE_URL": url}, Path("."))
        settings = database({"DATABASE_URL": "postgresql://u:p%23x@host:5432/study?sslmode=require"}, Path("."))
        self.assertEqual(settings["PASSWORD"], "p#x")
        self.assertEqual(settings["OPTIONS"]["sslmode"], "require")
