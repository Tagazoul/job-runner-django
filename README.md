# Django Job Runner

A Django application that uses Celery and Redis to schedule and execute jobs remotely via SSH.

## Features

- **Job Scheduling**: Schedule jobs to run at specific times or intervals using Celery Beat
- **Remote Execution**: Execute jobs on remote servers via SSH
- **Job Monitoring**: Track job execution status and history
- **Dockerized**: Easy deployment using Docker Compose
- **Configurable**: Environment-based configuration for different environments

## Technology Stack

- **Django**: Web framework for the application
- **Celery**: Distributed task queue for job scheduling and execution
- **Redis**: Message broker for Celery
- **SQLite**: Database for storing job information (can be configured to use other databases)
- **Paramiko**: Python SSH library for remote execution
- **Docker**: Containerization for easy deployment

## Quick Start

### 1. Configure Environment Variables

Copy the `.env.example` file to `.env` and configure the necessary environment variables:

```bash
cp .env.example .env
```
Edit the `.env` file with your configuration.


### 2. Start the Application

Use Docker Compose to start all the services:

```bash
docker compose up
```

This will start:
- Django web server
- Celery worker
- Celery beat (for scheduling)
- Redis server

### 3. Access the Application

The Django application will be available at `http://localhost:8000`

## Configuration

### Environment Variables

| Variable | Description | Example |
|----------|-------------|---------|
| `DJANGO_SETTINGS_MODULE` | Django settings module | `job_runner_django.settings` |
| `CELERY_BROKER_URL` | Celery broker URL | `redis://redis:6379/0` |
| `CELERY_RESULT_BACKEND` | Celery result backend | `redis://redis:6379/0` |
| `JOB_CONFIG_PATH` | Path to jobs configuration file | `/app/config_files/jobs.json` |
| `SSH_USER` | SSH username for remote execution | `user` |
| `SSH_KEY_PATH` | Path to SSH private key | `/ssh_keys/id_rsa` |

### Job Configuration

Jobs are configured in JSON format in the `jobs.json` file located in the `config_files/` directory.

Example job configuration:

```json
{
  "run_sales_report": {
    "server": "win-server-01.local",
    "ssh_user": "svc_job_runner",
    "ssh_key_path": "/ssh_keys/id_rsa",
    "command": "echo 'Hello World'",
    "schedule": {
      "interval": {
        "seconds": 3600
      }
    }
  },
  "clear_temp_files": {
    "server": "win-server-01.local",
    "ssh_user": "svc_job_runner",
    "ssh_key_path": "/ssh_keys/id_rsa",
    "command": "Remove-Item -Path C:\\Windows\\Temp\\* -Recurse -Force"
  }
}
```


## Usage

### Adding Jobs

Jobs can be added by editing the `jobs.json` file in the `config_files/` directory and then running the management command to import them:

```bash
docker exec -it job_runner_django python manage.py import_data
```

### Clearing Jobs

To clear all jobs from the database:

```bash
docker exec -it job_runner_django python manage.py clear_database
```

## License

MIT
