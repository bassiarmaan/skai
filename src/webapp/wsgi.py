import os
import sys
import logging

# Ensure src on path when deployed without installing the package
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC_DIR = os.path.join(PROJECT_ROOT, "src")
if SRC_DIR not in sys.path:
    sys.path.insert(0, SRC_DIR)

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

try:
    from webapp.app import app  # noqa: E402
    logger.info("Successfully imported Flask app")
except Exception as e:
    logger.error(f"Failed to import Flask app: {e}", exc_info=True)
    raise

# Gunicorn/uwsgi looks for `application`
application = app
logger.info("WSGI application initialized successfully")



