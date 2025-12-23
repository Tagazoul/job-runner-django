# Use an official Python runtime as a parent image
FROM python:3.12

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=job_runner_django.settings

# Set the working directory in the container
WORKDIR /app

# Install system dependencies required by paramiko
RUN apt-get update && apt-get install -y \
    build-essential \
    libssl-dev \
    libffi-dev \
    python3-dev \
    cargo \
    && rm -rf /var/lib/apt/lists/*

# Copy the requirements file and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire project directory into the container
COPY . .

# Create directories for SSH keys and configuration files
RUN mkdir -p /ssh_keys /app/db

# Make sure the app directory has proper permissions
RUN chmod -R 755 /app

# Expose the port the app runs on
EXPOSE 8000
