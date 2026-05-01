# Use a base image with Python
FROM python:3.9-slim-buster

# Set working directory inside the container
WORKDIR /app

# Copy the initialization script and its requirements from the build context
# The context is './init-sonarqube', so we copy from its root.
COPY ./init_sonarqube.py /app/init_sonarqube.py
COPY ./requirements.txt /app/requirements.txt

# Install Python dependencies from the new, correct path
RUN pip install --no-cache-dir -r /app/requirements.txt