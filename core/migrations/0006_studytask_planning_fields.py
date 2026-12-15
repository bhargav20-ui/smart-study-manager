from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("core", "0005_loginattempt_is_locked"),
    ]

    operations = [
        migrations.AddField(
            model_name="studytask",
            name="subject",
            field=models.CharField(blank=True, default="", max_length=80),
        ),
        migrations.AddField(
            model_name="studytask",
            name="priority",
            field=models.CharField(
                choices=[("low", "Low"), ("medium", "Medium"), ("high", "High")],
                default="medium",
                max_length=10,
            ),
        ),
        migrations.AddField(
            model_name="studytask",
            name="estimated_minutes",
            field=models.PositiveSmallIntegerField(blank=True, null=True),
        ),
        migrations.AddIndex(
            model_name="studytask",
            index=models.Index(
                fields=["user", "completed", "deadline"],
                name="task_user_status_due_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="loginattempt",
            index=models.Index(
                fields=["username", "ip_address", "success", "timestamp"],
                name="login_throttle_idx",
            ),
        ),
    ]
