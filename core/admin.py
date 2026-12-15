from django.contrib import admin

from .models import ActivityLog, FocusSession, LoginAttempt, StudyTask


@admin.register(StudyTask)
class StudyTaskAdmin(admin.ModelAdmin):
    list_display = ("title", "user", "subject", "priority", "deadline", "completed")
    list_filter = ("completed", "priority", "deadline", "subject")
    search_fields = ("title", "subject", "description", "user__username")
    readonly_fields = ("created_at", "completed_at")
    date_hierarchy = "deadline"


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ("user", "action", "timestamp")
    list_filter = ("timestamp",)
    search_fields = ("user__username", "action")
    readonly_fields = ("user", "action", "timestamp")


@admin.register(LoginAttempt)
class LoginAttemptAdmin(admin.ModelAdmin):
    list_display = ("username", "ip_address", "success", "timestamp", "is_locked")
    list_filter = ("success", "is_locked", "timestamp")
    search_fields = ("username", "ip_address")
    readonly_fields = ("username", "ip_address", "success", "timestamp", "is_locked")



@admin.register(FocusSession)
class FocusSessionAdmin(admin.ModelAdmin):
    list_display = ("user", "task", "duration_minutes", "completed_at")
    list_filter = ("completed_at",)
    search_fields = ("user__username", "task__title")
    readonly_fields = ("user", "task", "duration_minutes", "completed_at")
