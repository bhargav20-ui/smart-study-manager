from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import ActivityLog, StudyTask


class SmartStudyManagerTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="student_one",
            email="student@example.com",
            password="StrongPassword123!",
        )
        self.other_user = User.objects.create_user(
            username="student_two",
            email="other@example.com",
            password="AnotherStrong123!",
        )
        self.task = StudyTask.objects.create(
            user=self.user,
            title="Revise database normalization",
            description="Review 1NF, 2NF and 3NF.",
            deadline=timezone.localdate() + timedelta(days=2),
        )
        self.other_task = StudyTask.objects.create(
            user=self.other_user,
            title="Private task",
            description="This belongs to another account.",
            deadline=timezone.localdate() + timedelta(days=3),
        )

    def test_dashboard_requires_authentication(self):
        response = self.client.get(reverse("dashboard"))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('dashboard')}",
        )

    def test_dashboard_displays_only_signed_in_users_tasks(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, self.task.title)
        self.assertNotContains(response, self.other_task.title)

    def test_user_cannot_edit_another_users_task(self):
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("edit_task", args=[self.other_task.id])
        )
        self.assertEqual(response.status_code, 404)

    def test_user_cannot_toggle_another_users_task(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("toggle_task", args=[self.other_task.id])
        )
        self.assertEqual(response.status_code, 404)
        self.other_task.refresh_from_db()
        self.assertFalse(self.other_task.completed)

    def test_task_toggle_requires_post_and_updates_completion(self):
        self.client.force_login(self.user)
        url = reverse("toggle_task", args=[self.task.id])

        self.assertEqual(self.client.get(url).status_code, 405)

        response = self.client.post(url)
        self.assertRedirects(response, reverse("dashboard"))
        self.task.refresh_from_db()
        self.assertTrue(self.task.completed)
        self.assertIsNotNone(self.task.completed_at)
        self.assertTrue(
            ActivityLog.objects.filter(
                user=self.user,
                action__contains="Completed task",
            ).exists()
        )

    def test_task_delete_requires_post(self):
        self.client.force_login(self.user)
        url = reverse("delete_task", args=[self.task.id])

        self.assertEqual(self.client.get(url).status_code, 405)
        self.assertTrue(StudyTask.objects.filter(id=self.task.id).exists())

        response = self.client.post(url)
        self.assertRedirects(response, reverse("dashboard"))
        self.assertFalse(StudyTask.objects.filter(id=self.task.id).exists())

    def test_new_task_is_assigned_to_signed_in_user(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("add_task"),
            {
                "title": "Practice Python",
                "description": "Solve two coding problems.",
                "deadline": (timezone.localdate() + timedelta(days=1)).isoformat(),
            },
        )

        self.assertRedirects(response, reverse("dashboard"))
        created = StudyTask.objects.get(title="Practice Python")
        self.assertEqual(created.user, self.user)

    def test_login_authenticates_and_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("login"),
            {"username": "student_one", "password": "StrongPassword123!"},
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_registration_uses_django_password_hashing(self):
        response = self.client.post(
            reverse("register"),
            {
                "username": "new_student",
                "email": "new@student.example",
                "password1": "FreshPassword123!",
                "password2": "FreshPassword123!",
            },
        )
        self.assertRedirects(response, reverse("dashboard"))
        created = User.objects.get(username="new_student")
        self.assertNotEqual(created.password, "FreshPassword123!")
        self.assertTrue(created.check_password("FreshPassword123!"))
