import os
from pathlib import Path

import dj_database_url

BASE_DIR = Path(__file__).resolve().parent.parent

# On your laptop, secrets come from .env. On the host, from its settings page.
env_file = BASE_DIR / ".env"
if env_file.exists():
    for line in env_file.read_text().splitlines():
        name, _, value = line.partition("=")
        os.environ.setdefault(name.strip(), value.strip())

DEBUG = os.environ.get("DEBUG") == "1"
SECRET_KEY = os.environ.get("SECRET_KEY", "local-only-key")
ALLOWED_HOSTS = ["*"]
ROOT_URLCONF = "web.urls"
INSTALLED_APPS = ["web"]
# On the host DATABASE_URL points to Postgres. Without it we use a local SQLite file.
DATABASES = {"default": dj_database_url.config(
    default=f"sqlite:///{BASE_DIR / 'db.sqlite3'}")}
TEMPLATES = [{"BACKEND": "django.template.backends.django.DjangoTemplates",
              "APP_DIRS": True}]
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
USE_TZ = True

OPS_PASSWORD = os.environ.get("OPS_PASSWORD", "")

# Short for the demo. A real rollout would wait hours.
REMIND_AFTER_SECONDS = int(os.environ.get("REMIND_AFTER_SECONDS", "120"))

# Price of one outgoing message in rupees. The web chat costs nothing.
MESSAGE_COST_INR = float(os.environ.get("MESSAGE_COST_INR", "0"))

# Automatic contact: the scheduler must send this token
CRON_TOKEN = os.environ.get("CRON_TOKEN", "")
CONTACT_BATCH = int(os.environ.get("CONTACT_BATCH", "5"))        # new chats per run
MAX_AUTO_CHATS = int(os.environ.get("MAX_AUTO_CHATS", "100"))
# these customers were not on the page, so give them longer before the reminder
AUTO_REMIND_AFTER_SECONDS = int(os.environ.get("AUTO_REMIND_AFTER_SECONDS", "7200"))

# The test hooks only work when this flag is set
EVAL_HOOKS = os.environ.get("EVAL_HOOKS") == "1"
TMS_API_KEY = os.environ.get("TMS_API_KEY", "")
