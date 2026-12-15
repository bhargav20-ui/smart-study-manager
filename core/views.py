from datetime import timedelta

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import RegisterForm, StudyTaskForm
from .models import ActivityLog, LoginAttempt, StudyTask


def landing(request):
    """Show the public project landing page."""
    if request.user.is_authenticated:
        return redirect("dashboard")
    return render(request, "landing.html")


def user_login(request):
    """Authenticate a user and record the sign-in attempt."""
    if request.user.is_authenticated:
        return redirect("dashboard")

    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        ip_address = request.META.get("REMOTE_ADDR") or "0.0.0.0"
        lock_window_start = timezone.now() - timedelta(minutes=2)

        recent_failures = LoginAttempt.objects.filter(
            username=username,
            success=False,
            timestamp__gte=lock_window_start,
        )

        if recent_failures.count() >= 5:
            messages.error(
                request,
                "Too many unsuccessful attempts. Please try again in two minutes.",
            )
            return render(request, "login.html")

        user = authenticate(request, username=username, password=password)

        if user is not None:
            login(request, user)
            LoginAttempt.objects.create(
                username=username,
                ip_address=ip_address,
                success=True,
            )
            ActivityLog.objects.create(
                user=user,
                action="Signed in",
            )
            messages.success(request, f"Welcome back, {user.username}!")
            return redirect("dashboard")

        if username:
            LoginAttempt.objects.create(
                username=username,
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
    """Show only the signed-in user's tasks and progress."""
    user_tasks = StudyTask.objects.filter(user=request.user)
    tasks = user_tasks

    query = (request.GET.get("q") or "").strip()
    status = request.GET.get("status", "all")

    if query:
        tasks = tasks.filter(
            Q(title__icontains=query) | Q(description__icontains=query)
        )

    if status == "completed":
        tasks = tasks.filter(completed=True)
    elif status == "pending":
        tasks = tasks.filter(completed=False)
    elif status == "overdue":
        tasks = tasks.filter(completed=False, deadline__lt=timezone.localdate())

    total_tasks = user_tasks.count()
    completed_tasks = user_tasks.filter(completed=True).count()
    pending_tasks = total_tasks - completed_tasks
    overdue_tasks = user_tasks.filter(
        completed=False,
        deadline__lt=timezone.localdate(),
    ).count()
    progress = round((completed_tasks / total_tasks) * 100) if total_tasks else 0

    context = {
        "tasks": tasks.order_by("completed", "deadline", "-created_at"),
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": pending_tasks,
        "overdue_tasks": overdue_tasks,
        "progress": progress,
        "query": query,
        "status": status,
        "today": timezone.localdate(),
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


@login_required(login_url="login")
def profile(request):
    tasks = StudyTask.objects.filter(user=request.user)
    total_tasks = tasks.count()
    completed_tasks = tasks.filter(completed=True).count()
    progress = round((completed_tasks / total_tasks) * 100) if total_tasks else 0
    logs = ActivityLog.objects.filter(user=request.user).order_by("-timestamp")[:10]

    context = {
        "total_tasks": total_tasks,
        "completed_tasks": completed_tasks,
        "pending_tasks": total_tasks - completed_tasks,
        "progress": progress,
        "logs": logs,
    }
    return render(request, "profile.html", context)


@login_required(login_url="login")
@require_POST
def user_logout(request):
    ActivityLog.objects.create(user=request.user, action="Signed out")
    logout(request)
    messages.success(request, "You have been signed out.")
    return redirect("landing")
