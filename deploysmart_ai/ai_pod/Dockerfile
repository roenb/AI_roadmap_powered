FROM python:3.9-slim

WORKDIR /app

# --- 1. System Dependencies ---
# [FIX] Added 'zstd' which is now required by the Ollama installer
RUN apt-get update && apt-get install -y \
    curl \
    git \
    build-essential \
    zstd \
    && rm -rf /var/lib/apt/lists/*

# --- 2. Install Ollama (AI Model Runner) ---
RUN echo "Installing Ollama..." && \
    curl -fsSL https://ollama.com/install.sh | bash && \
    echo "Verifying Ollama installation..." && \
    ollama --version

# --- 3. Python Dependencies ---
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# --- 4. Application Code ---
COPY . .

# --- 5. Launch ---
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]