# flake8: noqa
from dotenv import load_dotenv

load_dotenv()

import os

AUTH0_DOMAIN = os.environ.get("AUTH0_DOMAIN", "")
AUTH0_URL = os.environ.get("AUTH0_URL", f"https://{AUTH0_DOMAIN}/")
AUTH0_API_AUDIENCE = os.environ.get("AUTH0_API_AUDIENCE")
AUTH0_ALGORITHMS = os.environ.get("AUTH0_ALGORITHMS", "RS256").split(",")
AUTH0_CLIENT_ID = os.environ.get("AUTH0_CLIENT_ID")
AUTH0_API_CLIENT_SECRET = os.environ.get("AUTH0_API_CLIENT_SECRET")
SENTRY_DNS = os.environ.get("SENTRY_DNS")
SENTRY_ENVIRONMENT = os.environ.get("SENTRY_ENVIRONMENT")
VERSION = os.environ.get("VERSION")
