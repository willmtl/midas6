import os

SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "dev-only")  # no web views served
INSTALLED_APPS = ["youtube", "google_trends"]
USE_TZ = True
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "sentiment"),
        "USER": os.environ.get("POSTGRES_USER", "rotation"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "rotation"),
        "HOST": os.environ.get("POSTGRES_HOST", "db"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}
