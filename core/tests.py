from datetime import timedelta

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import ActivityLog, FocusSession, LoginAttempt, StudyTask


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
            subject="DBMS",
            description="Review 1NF, 2NF and 3NF.",
            deadline=timezone.localdate() + timedelta(days=2),
            priority=StudyTask.PRIORITY_HIGH,
            estimated_minutes=45,
        )
        self.other_task = StudyTask.objects.create(
            user=self.other_user,
            title="Private task",
            subject="Networks",
            description="This belongs to another account.",
            deadline=timezone.localdate() + timedelta(days=3),
        )

    def test_health_endpoint_checks_database_readiness(self):
        response = self.client.get(reverse("health_check"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["status"], "ok")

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

    def test_dashboard_filters_by_subject_and_priority(self):
        StudyTask.objects.create(
            user=self.user,
            title="Review DBMS indexing",
            subject="DBMS",
            deadline=timezone.localdate() + timedelta(days=4),
            priority=StudyTask.PRIORITY_LOW,
        )
        self.client.force_login(self.user)
        response = self.client.get(
            reverse("dashboard"),
            {"subject": "DBMS", "priority": "high"},
        )

        self.assertContains(response, self.task.title)
        visible_titles = list(
            response.context["tasks"].values_list("title", flat=True)
        )
        self.assertEqual(visible_titles, [self.task.title])
        self.assertNotIn(self.other_task.title, visible_titles)

    def test_dashboard_search_includes_subject(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard"), {"q": "DBMS"})
        self.assertContains(response, self.task.title)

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

    def test_new_task_is_assigned_to_signed_in_user_with_planning_fields(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("add_task"),
            {
                "title": "Practice Python",
                "subject": "Programming",
                "description": "Solve two coding problems.",
                "deadline": (timezone.localdate() + timedelta(days=1)).isoformat(),
                "priority": "high",
                "estimated_minutes": "60",
            },
        )

        self.assertRedirects(response, reverse("dashboard"))
        created = StudyTask.objects.get(title="Practice Python")
        self.assertEqual(created.user, self.user)
        self.assertEqual(created.subject, "Programming")
        self.assertEqual(created.priority, StudyTask.PRIORITY_HIGH)
        self.assertEqual(created.estimated_minutes, 60)

    def test_task_form_rejects_unreasonable_estimates(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("add_task"),
            {
                "title": "Unrealistic session",
                "subject": "Study",
                "description": "",
                "deadline": (timezone.localdate() + timedelta(days=1)).isoformat(),
                "priority": "medium",
                "estimated_minutes": "601",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Study time must be between 5 and 600 minutes.")
        self.assertFalse(StudyTask.objects.filter(title="Unrealistic session").exists())

    def test_csv_export_is_private_and_sanitizes_formulas(self):
        StudyTask.objects.create(
            user=self.user,
            title="=1+1",
            subject="Spreadsheet safety",
            deadline=timezone.localdate() + timedelta(days=1),
        )
        self.client.force_login(self.user)
        response = self.client.get(reverse("export_tasks"))

        self.assertEqual(response.status_code, 200)
        self.assertIn("text/csv", response["Content-Type"])
        self.assertIn(b"'=1+1", response.content)
        self.assertNotIn(b"Private task", response.content)
        self.assertIn(b"Revise database normalization", response.content)

    def test_csv_export_requires_authentication(self):
        response = self.client.get(reverse("export_tasks"))
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('export_tasks')}",
        )

    def test_login_authenticates_and_redirects_to_dashboard(self):
        response = self.client.post(
            reverse("login"),
            {"username": "student_one", "password": "StrongPassword123!"},
        )
        self.assertRedirects(response, reverse("dashboard"))
        self.assertTrue(response.wsgi_request.user.is_authenticated)

    def test_login_throttle_is_scoped_to_username_and_ip(self):
        for _ in range(5):
            self.client.post(
                reverse("login"),
                {"username": "student_one", "password": "wrong-password"},
                REMOTE_ADDR="203.0.113.10",
            )

        response = self.client.post(
            reverse("login"),
            {"username": "student_one", "password": "wrong-password"},
            REMOTE_ADDR="203.0.113.10",
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Too many unsuccessful attempts")
        self.assertEqual(
            LoginAttempt.objects.filter(
                username="student_one",
                ip_address="203.0.113.10",
                success=False,
            ).count(),
            5,
        )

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

    def test_completed_focus_session_is_saved_for_current_user(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("save_focus_session"),
            {"duration_minutes": "25", "task_id": str(self.task.id)},
        )
        self.assertRedirects(response, reverse("dashboard"))
        session = FocusSession.objects.get(user=self.user)
        self.assertEqual(session.task, self.task)
        self.assertEqual(session.duration_minutes, 25)

    def test_focus_session_rejects_duration_outside_allowed_range(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("save_focus_session"),
            {"duration_minutes": "181"},
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(FocusSession.objects.filter(user=self.user).exists())

    def test_focus_session_cannot_use_a_task_owned_by_a_different_user(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("save_focus_session"),
            {"duration_minutes": "25", "task_id": str(self.other_task.id)},
        )
        self.assertEqual(response.status_code, 404)
        self.assertFalse(FocusSession.objects.filter(user=self.user).exists())

    def test_focus_session_requires_authentication(self):
        response = self.client.post(
            reverse("save_focus_session"),
            {"duration_minutes": "25"},
        )
        self.assertRedirects(
            response,
            f"{reverse('login')}?next={reverse('save_focus_session')}",
        )

    def test_user_cannot_delete_a_task_owned_by_a_different_user(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("delete_task", args=[self.other_task.id])
        )
        self.assertEqual(response.status_code, 404)
        self.assertTrue(StudyTask.objects.filter(id=self.other_task.id).exists())
