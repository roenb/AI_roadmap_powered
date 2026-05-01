FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1

# Install system deps and dos2unix
RUN apt-get update && \
    apt-get install -y --no-install-recommends curl dos2unix && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt /app/requirements.txt

# Normalize line endings (in case of CRLF)
RUN dos2unix /app/requirements.txt 2>/dev/null || true

RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy the worker code
COPY . /app

# Normalize any shell scripts
RUN find /app -maxdepth 1 -type f -name "*.sh" -exec dos2unix {} \; 2>/dev/null || true

EXPOSE 8002

# ✅ FIX: run the actual module that exists, with the right port
CMD ["uvicorn", "llm_worker:app", "--host", "0.0.0.0", "--port", "8002"]