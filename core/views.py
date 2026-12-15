import csv
import hashlib
from django.contrib.auth.models import User
from django.utils.http import url_has_allowed_host_and_scheme
from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import connection
from django.db.models import Case, IntegerField, Q, Sum, Value, When
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from .forms import RegisterForm, StudyTaskForm
from .models import ActivityLog, FocusSession, LoginAttempt, StudyTask


def landing(request):
    """Show the public project landing page."""
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "landing.html")


def health_check(request):
    """Lightweight readiness endpoint for the hosting platform."""
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            cursor.fetchone()
    except Exception:
        return JsonResponse({"status": "unhealthy"}, status=503)
    return JsonResponse({"status": "ok", "service": "smart-study-manager"})


def login_name(identifier):
    """Prefer exact usernames. Never choose arbitrarily between legacy matches."""
    identifier = User.normalize_username(identifier.strip())
    if not identifier or len(identifier) > 254:
        return ""
    matches = Q(username__iexact=identifier)
    if "@" in identifier:
        matches |= Q(email__iexact=identifier)
    names = list(User.objects.filter(matches).values_list("username", flat=True)[:2])
    if len(names) == 1:
        return names[0]
    return identifier


def user_login(request):
    """Authenticate a user and rate-limit failures for a username/IP pair."""
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = login_name(request.POST.get("username") or "")
        throttle_key = username.casefold()
        if len(throttle_key) > 150:
            throttle_key = hashlib.sha256(throttle_key.encode()).hexdigest()
        password = request.POST.get("password") or ""
        ip_address = request.META.get("REMOTE_ADDR") or "127.0.0.1"
        lock_window_start = timezone.now() - timedelta(minutes=2)

        recent_failures = LoginAttempt.objects.filter(
            username=throttle_key,
            ip_address=ip_address,
            success=False,
            timestamp__gte=lock_window_start,
        )

        if recent_failures.count() >= 5:
            messages.error(
                request,
                "Too many unsuccessful attempts from this device. Try again in two minutes.",
            )
            return render(request, "login.html")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            if request.POST.get("remember") == "yes":
                request.session.set_expiry(14 * 24 * 3600)
            recent_failures.delete()
            LoginAttempt.objects.create(
                username=throttle_key,
                ip_address=ip_address,
                success=True,
            )
            ActivityLog.objects.create(user=user, action="Signed in")
            messages.success(request, f"Welcome back, {user.username}!")
            target = request.GET.get("next", "")
            if target.startswith("/") and url_has_allowed_host_and_scheme(
                target, allowed_hosts={request.get_host()}, require_https=request.is_secure()
            ):
                return redirect(target)
            return redirect("dashboard")

        if username:
            LoginAttempt.objects.create(
                username=throttle_key,
                ip_address=ip_address,
                success=False,
            )
        messages.error(request, "Invalid username or password.")

    return render(request, "login.html")


def register(request):
    """Create an account using Django's built-in password handling."""
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            ActivityLog.objects.create(user=user, action="Created an account")
            messages.success(request, "Your account is ready. Welcome!")
            return redirect("dashboard")
    else:
        form = RegisterForm()

    return render(request, "register.html", {"form": form})


@login_required(login_url="login")
def dashboard(request):
    """Show the signed-in user's study tasks, summary metrics, and filters."""
    user_tasks = StudyTask.objects.filter(user=request.user)
    tasks = user_tasks

    query = (request.GET.get("q") or "").strip()
    status = request.GET.get("status", "all")
    priority = request.GET.get("priority", "all")
    subject = (request.GET.get("subject") or "").strip()
    sort = request.GET.get("sort", "deadline")

    if query:
        tasks = tasks.filter(
            Q(title__icontains=query)
            | Q(subject__icontains=query)
            | Q(description__icontains=query)
        )

    if status == "completed":
        tasks = tasks.filter(completed=True)
    elif status == "pending":
        tasks = tasks.filter(completed=False)
    elif status == "overdue":
        tasks = tasks.filter(completed=False, deadline__lt=timezone.localdate())
    elif status != "all":
        status = "all"

    valid_priorities = dict(StudyTask.PRIORITY_CHOICES)
    if priority in valid_priorities:
        tasks = tasks.filter(priority=priority)
    else:
        priority = "all"

    if subject:
        tasks = tasks.filter(subject=subject)

    if sort == "priority":
        priority_rank = Case(
            When(priority=StudyTask.PRIORITY_HIGH, then=Value(0)),
            When(priority=StudyTask.PRIORITY_MEDIUM, then=Value(1)),
            default=Value(2),
            output_field=IntegerField(),
        )
        tasks = tasks.annotate(priority_rank=priority_rank).order_by(
            "completed", "priority_rank", "deadline"
        )
    elif sort == "newest":
        tasks = tasks.order_by("completed", "-created_at")
    else:
        sort = "deadline"
        tasks = tasks.order_by("completed", "deadline", "-created_at")

    today = timezone.localdate()
    week_start = timezone.now() - timedelta(days=7)
    user_focus_sessions = FocusSession.objects.filter(user=request.user)
    focus_minutes_this_week = (
        user_focus_sessions.filter(completed_at__gte=week_start)
        .aggregate(total=Sum("duration_minutes"))["total"]
        or 0
    )
    focus_sessions_this_week = user_focus_sessions.filter(
        completed_at__gte=week_start
    ).count()
    total_focus_minutes = (
        user_focus_sessions.aggregate(total=Sum("duration_minutes"))["total"]
        or 0
    )
    total_tasks = user_tasks.count()
    completed_tasks = user_tasks.filter(completed=True).count()
    pending_tasks = total_tasks - completed_tasks
    overdue_tasks = user_tasks.filter(
        completed=False,
        deadline__lt=today,
    ).count()
    due_soon_tasks = user_tasks.filter(
        completed=False,
        deadline__gte=today,
        deadline__lte=today + timedelta(days=7),
    ).count()
    progress = round((completed_tasks / total_tasks) * 100) if total_tasks else 0
    planned_minutes = (
        user_tasks.filter(completed=False).aggregate(total=Sum("estimated_minutes"))["total"]
        or 0
    )
    completed_this_week = user_tasks.filter(
        completed=True,
        completed_at__gte=timezone.now() - timedelta(days=7),
    ).count()

    context = {
        "tasks": tasks,
        "task_count": tasks.count(),
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
        "overdue_tasks": overdue_tasks,
        "due_soon_tasks": due_soon_tasks,
        "progress": progress,
        "planned_minutes": planned_minutes,
        "completed_this_week": completed_this_week,
        "focus_tasks": user_tasks.filter(completed=False).order_by("deadline", "title")[:25],
        "focus_minutes_this_week": focus_minutes_this_week,
        "focus_sessions_this_week": focus_sessions_this_week,
        "total_focus_minutes": total_focus_minutes,
        "query": query,
        "status": status,
        "priority": priority,
        "subject": subject,
        "sort": sort,
        "priority_choices": StudyTask.PRIORITY_CHOICES,
        "subject_options": (
            user_tasks.exclude(subject="")
            .values_list("subject", flat=True)
            .distinct()
            .order_by("subject")
        ),
        "today": today,
    }
    return render(request, "home.html", context)


@login_required(login_url="login")
def add_task(request):
    if request.method == "POST":
        form = StudyTaskForm(request.POST)
        if form.is_valid():
            task = form.save(commit=False)
            task.user = request.user
            task.save()
            ActivityLog.objects.create(
                user=request.user,
                action=f"Created task: {task.title}",
            )
            messages.success(request, "Study task added.")
            return redirect("dashboard")
    else:
        form = StudyTaskForm()

    return render(request, "add_task.html", {"form": form})


@login_required(login_url="login")
def edit_task(request, task_id):
    task = get_object_or_404(StudyTask, id=task_id, user=request.user)

    if request.method == "POST":
        form = StudyTaskForm(request.POST, instance=task)
        if form.is_valid():
            task = form.save()
            ActivityLog.objects.create(
                user=request.user,
                action=f"Updated task: {task.title}",
            )
            messages.success(request, "Study task updated.")
            return redirect("dashboard")
    else:
        form = StudyTaskForm(instance=task)

    return render(request, "edit_task.html", {"form": form, "task": task})


@login_required(login_url="login")
@require_POST
def delete_task(request, task_id):
    task = get_object_or_404(StudyTask, id=task_id, user=request.user)
    title = task.title
    task.delete()
    ActivityLog.objects.create(
        user=request.user,
        action=f"Deleted task: {title}",
    )
    messages.success(request, "Study task deleted.")
    return redirect("dashboard")


@login_required(login_url="login")
@require_POST
def complete_task(request, task_id):
    task = get_object_or_404(StudyTask, id=task_id, user=request.user)
    if not task.completed:
        task.completed = True
        task.completed_at = timezone.now()
        task.save(update_fields=["completed", "completed_at"])
        ActivityLog.objects.create(
            user=request.user,
            action=f"Completed task: {task.title}",
        )
        messages.success(request, "Nice work — task completed!")
    return redirect("dashboard")


@login_required(login_url="login")
@require_POST
def toggle_task(request, task_id):
    task = get_object_or_404(StudyTask, id=task_id, user=request.user)
    task.completed = not task.completed
    task.completed_at = timezone.now() if task.completed else None
    task.save(update_fields=["completed", "completed_at"])

    action = "Completed" if task.completed else "Reopened"
    ActivityLog.objects.create(
        user=request.user,
        action=f"{action} task: {task.title}",
    )
    messages.success(
        request,
        "Task marked as complete." if task.completed else "Task moved back to pending.",
    )
    return redirect("dashboard")


def _safe_csv_cell(value):
    """Prefix spreadsheet formula characters to prevent CSV formula injection."""
    text = "" if value is None else str(value)
    if text.lstrip(" \t\r\n")[:1] in {"=", "+", "-", "@"}:
        return "'" + text
    return text


@login_required(login_url="login")
@require_GET
def export_tasks(request):
    """Export only the current user's tasks to a spreadsheet-friendly CSV."""
    tasks = StudyTask.objects.filter(user=request.user).order_by("deadline", "title")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="smart-study-manager-tasks.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(
        ["Title", "Subject", "Description", "Deadline", "Priority", "Estimated minutes", "Status", "Created at", "Completed at"]
    )

    for task in tasks:
        writer.writerow(
            [
                _safe_csv_cell(task.title),
                _safe_csv_cell(task.subject),
                _safe_csv_cell(task.description),
                task.deadline.isoformat(),
                task.get_priority_display(),
                task.estimated_minutes or "",
                "Completed" if task.completed else "Pending",
                timezone.localtime(task.created_at).isoformat(),
                timezone.localtime(task.completed_at).isoformat() if task.completed_at else "",
            ]
        )

    ActivityLog.objects.create(user=request.user, action="Exported study tasks to CSV")
    return response


@login_required(login_url="login")
@require_POST
def save_focus_session(request):
    """Record a completed focus session for the authenticated user."""
    try:
        duration_minutes = int(request.POST.get("duration_minutes", ""))
    except (TypeError, ValueError):
        return JsonResponse({"error": "Enter a valid session duration."}, status=400)

    if not 5 <= duration_minutes <= 180:
        return JsonResponse(
            {"error": "Focus sessions must be between 5 and 180 minutes."},
            status=400,
        )

    task_id = (request.POST.get("task_id") or "").strip()
    task = None
    if task_id:
        try:
            task_id = int(task_id)
        except ValueError:
            return JsonResponse({"error": "Invalid task selection."}, status=400)
        task = get_object_or_404(StudyTask, id=task_id, user=request.user)

    session = FocusSession.objects.create(
        user=request.user,
        task=task,
        duration_minutes=duration_minutes,
    )
    description = (
        f"Completed a {duration_minutes}-minute focus session on {task.title}"
        if task
        else f"Completed a {duration_minutes}-minute focus session"
    )
    ActivityLog.objects.create(user=request.user, action=description)
    messages.success(request, f"{duration_minutes}-minute focus session saved. Nice work!")
    return redirect("dashboard")


@login_required(login_url="login")
def profile(request):
    tasks = StudyTask.objects.filter(user=request.user)
    total_tasks = tasks.count()
    completed_tasks = tasks.filter(completed=True).count()
    progress = round((completed_tasks / total_tasks) * 100) if total_tasks else 0
    logs = ActivityLog.objects.filter(user=request.user).order_by("-timestamp")[:10]
    focus_sessions = FocusSession.objects.filter(user=request.user)
    focus_minutes = (
        focus_sessions.aggregate(total=Sum("duration_minutes"))["total"] or 0
    )

    context = {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": total_tasks - completed_tasks,
        "progress": progress,
        "logs": logs,
        "focus_minutes": focus_minutes,
        "focus_session_count": focus_sessions.count(),
        "recent_focus_sessions": focus_sessions.select_related("task")[:5],
    }
    return render(request, "profile.html", context)


@login_required(login_url="login")
@require_POST
def user_logout(request):
    ActivityLog.objects.create(user=request.user, action="Signed out")
    logout(request)
    messages.success(request, "You have been signed out.")
    return redirect("landing")
