import os
import sys

# Ensure src on path when deployed without installing the package
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

from webapp.app import app  # noqa: E402

# Gunicorn/uwsgi looks for `application`
application = app


