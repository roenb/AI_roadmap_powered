import logging
import sys

# Use basic configuration for simplicity in a self-contained environment
# In a real app, use structured logging (e.g., loguru, python-json-logger)

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"
LOG_LEVEL = logging.INFO

# Configure a logger instance that can be imported by all modules
logging.basicConfig(
    level=LOG_LEVEL,
    format=LOG_FORMAT,
    stream=sys.stdout,
)

logger = logging.getLogger("SmartTasksGateway")
