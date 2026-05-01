FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies first (cache layer optimization)
COPY gateway/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# ────────────────────────────────────────────────────────────────
# Copy SHARED SCHEMAS (critical for cross-service models)
# Assumes shared_schemas/ is in the parent directory of gateway/
# Adjust path if your folder structure is different
# ────────────────────────────────────────────────────────────────
COPY ../shared_schemas /app/shared_schemas

# Copy gateway application code
COPY gateway /app

# Copy entrypoint script
COPY gateway/entrypoint.sh /usr/local/bin/entrypoint.sh
RUN chmod +x /usr/local/bin/entrypoint.sh

# ────────────────────────────────────────────────────────────────
# Ensure Python can find the shared schemas package
# This makes imports like `from deploysmart_ai_schemas.user import ...` work
# ────────────────────────────────────────────────────────────────
ENV PYTHONPATH=/app:/app/shared_schemas:${PYTHONPATH}

EXPOSE 8002

ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]