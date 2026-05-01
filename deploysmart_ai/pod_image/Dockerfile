# The Lightweight User Pod Image
# Designed for < 5s boot time

FROM python:3.9-slim

WORKDIR /app

# Install minimal dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the Application Logic (The Brain)
COPY . /app

# Expose port
EXPOSE 8000

# ENV variable defaults (Can be overridden by FleetManager)
ENV BACK_PROPAGATION_ENABLED=true

# Start fast
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]