from django.contrib.auth.models import User
from django.db import models


class StudyTask(models.Model):
    PRIORITY_LOW = "low"
    PRIORITY_MEDIUM = "medium"
    PRIORITY_HIGH = "high"
    PRIORITY_CHOICES = [
        (PRIORITY_LOW, "Low"),
        (PRIORITY_MEDIUM, "Medium"),
        (PRIORITY_HIGH, "High"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    subject = models.CharField(max_length=80, blank=True, default="")
    description = models.TextField(blank=True)
    deadline = models.DateField()
    priority = models.CharField(
        max_length=10,
        choices=PRIORITY_CHOICES,
        default=PRIORITY_MEDIUM,
    )
    estimated_minutes = models.PositiveSmallIntegerField(null=True, blank=True)
    completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["user", "completed", "deadline"],
                name="task_user_status_due_idx",
            ),
        ]

    def __str__(self):
        return self.title


class ActivityLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    action = models.CharField(max_length=255)
    timestamp = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} - {self.action} ({self.timestamp:%H:%M %d-%m-%Y})"


class LoginAttempt(models.Model):
    username = models.CharField(max_length=150)
    ip_address = models.GenericIPAddressField()
    success = models.BooleanField()
    timestamp = models.DateTimeField(auto_now_add=True)
    is_locked = models.BooleanField(default=False)

    class Meta:
        indexes = [
            models.Index(
                fields=["username", "ip_address", "success", "timestamp"],
                name="login_throttle_idx",
            ),
        ]

    def __str__(self):
        status = "Success" if self.success else "Failed"
        return f"{self.username} - {status} ({self.ip_address}) [{self.timestamp:%H:%M %d-%m-%Y}]"



class FocusSession(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="focus_sessions")
    task = models.ForeignKey(
        StudyTask,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="focus_sessions",
    )
    duration_minutes = models.PositiveSmallIntegerField()
    completed_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        indexes = [
            models.Index(
                fields=["user", "completed_at"],
                name="focus_user_completed_idx",
            ),
        ]
        ordering = ["-completed_at"]

    def __str__(self):
        return f"{self.user.username} - {self.duration_minutes} minute focus session"
