from django.urls import path

from . import views


urlpatterns = [
    path("", views.landing, name="landing"),
    path("health/", views.health_check, name="health_check"),
    path("login/", views.user_login, name="login"),
    path("register/", views.register, name="register"),
    path("logout/", views.user_logout, name="logout"),
    path("dashboard/", views.dashboard, name="dashboard"),
    path("profile/", views.profile, name="profile"),
    path("add/", views.add_task, name="add_task"),
    path("edit/<int:task_id>/", views.edit_task, name="edit_task"),
    path("complete/<int:task_id>/", views.complete_task, name="complete_task"),
    path("delete/<int:task_id>/", views.delete_task, name="delete_task"),
    path("toggle/<int:task_id>/", views.toggle_task, name="toggle_task"),
    path("export/csv/", views.export_tasks, name="export_tasks"),
    path("focus/save/", views.save_focus_session, name="save_focus_session"),
]
