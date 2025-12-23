import json
import logging
from django.conf import settings
from django_celery_beat.models import PeriodicTask, IntervalSchedule, CrontabSchedule
from .models import Job

logger = logging.getLogger(__name__)

def setup_periodic_tasks():
    """
    Set up periodic tasks in Celery Beat based on job configurations.
    This function creates or updates periodic tasks for each job that has a schedule.
    """
    try:
        # Get all jobs with schedule configuration
        scheduled_jobs = Job.objects.filter(schedule_config__isnull=False)
        
        for job in scheduled_jobs:
            schedule_config = job.schedule_config
            
            # Skip jobs without valid schedule configuration
            if not schedule_config:
                continue
            
            # Create or update periodic task based on schedule type
            if 'cron' in schedule_config:
                _create_cron_task(job, schedule_config['cron'])
            elif 'interval' in schedule_config:
                _create_interval_task(job, schedule_config['interval'])
            
        # Clean up any periodic tasks for jobs that no longer exist or have no schedule
        _cleanup_obsolete_tasks()
        
        logger.info("Successfully set up periodic tasks")
    except Exception as e:
        logger.error(f"Error setting up periodic tasks: {e}")

def _create_cron_task(job, cron_config):
    """
    Create or update a cron-based periodic task.
    """
    # Map cron configuration to Django Celery Beat CrontabSchedule fields
    crontab_kwargs = {
        'minute': cron_config.get('minute', '*'),
        'hour': cron_config.get('hour', '*'),
        'day_of_week': cron_config.get('day_of_week', '*'),
        'day_of_month': cron_config.get('day', '*'),
        'month_of_year': cron_config.get('month', '*'),
        'timezone': settings.TIME_ZONE
    }
    
    # Create or get the CrontabSchedule
    crontab, created = CrontabSchedule.objects.get_or_create(**crontab_kwargs)
    
    # Create or update the PeriodicTask
    task_name = f"job_{job.id}_{job.name}"
    task_kwargs = json.dumps({'job_id': job.id, 'user_id': None})
    
    PeriodicTask.objects.update_or_create(
        name=task_name,
        defaults={
            'task': 'app.tasks.execute_ssh_job',
            'crontab': crontab,
            'kwargs': task_kwargs,
            'one_off': False,
            'enabled': True,
            'description': f'Job: {job.name} on {job.server}'
        }
    )
    
    logger.info(f"Set up cron task for job {job.name}")

def _create_interval_task(job, interval_config):
    """
    Create or update an interval-based periodic task.
    """
    # Calculate total seconds from interval configuration
    seconds = interval_config.get('seconds', 0)
    minutes = interval_config.get('minutes', 0)
    hours = interval_config.get('hours', 0)
    days = interval_config.get('days', 0)
    
    total_seconds = seconds + (minutes * 60) + (hours * 3600) + (days * 86400)
    
    # Create or get the IntervalSchedule
    interval, created = IntervalSchedule.objects.get_or_create(
        every=total_seconds,
        period=IntervalSchedule.SECONDS
    )
    
    # Create or update the PeriodicTask
    task_name = f"job_{job.id}_{job.name}"
    task_kwargs = json.dumps({'job_id': job.id, 'user_id': None})
    
    PeriodicTask.objects.update_or_create(
        name=task_name,
        defaults={
            'task': 'app.tasks.execute_ssh_job',
            'interval': interval,
            'kwargs': task_kwargs,
            'one_off': False,
            'enabled': True,
            'description': f'Job: {job.name} on {job.server}'
        }
    )
    
    logger.info(f"Set up interval task for job {job.name}")

def _cleanup_obsolete_tasks():
    """
    Remove periodic tasks for jobs that no longer exist or have no schedule.
    """
    # Get all job IDs that have schedules
    valid_job_ids = set(Job.objects.filter(schedule_config__isnull=False).values_list('id', flat=True))
    
    # Find all PeriodicTasks related to jobs
    for task in PeriodicTask.objects.filter(task='app.tasks.execute_ssh_job'):
        try:
            job_id = int(task.name.split('_')[1])
            if job_id not in valid_job_ids:
                task.delete()
                logger.info(f"Removed obsolete task: {task.name}")
        except (IndexError, ValueError):
            logger.warning(f"Could not parse job ID from task name: {task.name}")