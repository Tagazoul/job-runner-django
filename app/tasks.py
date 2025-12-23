import os
import paramiko
from django.utils import timezone
from .models import Job, JobExecution
from celery import shared_task
import logging

logger = logging.getLogger('django')

@shared_task
def execute_ssh_job(job_id, user_id=None):
    """
    Connects to a remote server via SSH, executes a command,
    and logs the execution details.
    """
    try:
        job = Job.objects.get(id=job_id)
    except Job.DoesNotExist:
        print(f"Job with ID {job_id} not found.")
        return

    logger.info(f"Starting job: {job.name}")
    print(f"Starting job: {job.name}")
    # 1. Create the initial log entry
    execution = JobExecution.objects.create(
        job=job,
        user_id=user_id,
        status='RUNNING'
    )

    ssh = None
    try:
        # 2. Get SSH credentials from Job model
        ssh_user = job.ssh_user or os.environ.get('SSH_USER')
        ssh_host = job.server
        ssh_key_path = job.ssh_key_path or os.environ.get('SSH_KEY_PATH')
        logger.info([ssh_user, ssh_key_path, ssh_host])
        if not all([ssh_user, ssh_key_path, ssh_host]):
            raise ValueError("Missing SSH_USER, SSH_KEY_PATH, or server host")

        # 3. Connect with Paramiko
        ssh = paramiko.SSHClient()
        ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())

        # Load private key and connect
        key = paramiko.RSAKey.from_private_key_file(ssh_key_path)
        ssh.connect(ssh_host, username=ssh_user, pkey=key, timeout=10)

        # 4. Execute the command
        stdin, stdout, stderr = ssh.exec_command(job.command)

        # 5. Get output
        output_data = stdout.read().decode('utf-8')
        error_data = stderr.read().decode('utf-8')

        if error_data:
            execution.status = 'FAILED'
            execution.output = f"STDOUT:\n{output_data}\n\nSTDERR:\n{error_data}"
            print(f"Job failed: {job.name}\n{error_data}")
        else:
            execution.status = 'SUCCESS'
            execution.output = output_data
            print(f"Job succeeded: {job.name}")

    except Exception as e:
        print(f"Critical error executing job {job.name}: {e}")
        execution.status = 'FAILED'
        execution.output = str(e)

    finally:
        # 6. Close connection and save final state
        if ssh:
            ssh.close()

        execution.timestamp_end = timezone.now()
        execution.save()
        print(f"Finished job: {job.name}")