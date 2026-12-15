"""Build Django database configuration without logging credentials."""
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlsplit

from django.core.exceptions import ImproperlyConfigured


def database(env, base_dir):
    url = env.get("DATABASE_URL", "").strip()
    path = env.get("SQLITE_DATABASE_PATH", "").strip()
    if url:
        try:
            parts = urlsplit(url)
            if (parts.scheme not in {"postgres", "postgresql"} or not parts.hostname
                    or not parts.username or not parts.password or not parts.path.strip("/")
                    or parts.fragment):
                raise ValueError
            options = dict(parse_qsl(parts.query))
            sslmode = options.get("sslmode", "require")
            if sslmode not in {"require", "verify-ca", "verify-full"}:
                raise ValueError
            return {
                "ENGINE": "django.db.backends.postgresql",
                "HOST": parts.hostname,
                "PORT": parts.port or 5432,
                "USER": unquote(parts.username),
                "PASSWORD": unquote(parts.password),
                "NAME": unquote(parts.path[1:]),
                "CONN_MAX_AGE": 0,
                "DISABLE_SERVER_SIDE_CURSORS": True,
                "OPTIONS": {
                    "sslmode": sslmode, "connect_timeout": 8,
                    **{k: options[k] for k in ("channel_binding", "options") if k in options},
                },
            }
        except ValueError:
            raise ImproperlyConfigured("Check the PostgreSQL DATABASE_URL and TLS settings.") from None
    if env.get("RENDER") or env.get("RENDER_EXTERNAL_HOSTNAME"):
        if not path or not Path(path).is_absolute() or not Path(path).parent.is_mount():
            raise ImproperlyConfigured(
                "Configure DATABASE_URL or set SQLITE_DATABASE_PATH directly on a persistent mount. "
                "Refusing to store student accounts on temporary Render storage."
            )
    return {"ENGINE": "django.db.backends.sqlite3", "NAME": path or str(base_dir / "db.sqlite3")}
