from django.db import models
from django.contrib.auth.models import User
from django.contrib.postgres.fields import JSONField
from django.utils import timezone
import json

class Job(models.Model):
    name = models.CharField(max_length=255, unique=True)
    server = models.CharField(max_length=255)
    ssh_user = models.CharField(max_length=255, blank=True, null=True)
    ssh_key_path = models.CharField(max_length=255, blank=True, null=True)
    command = models.TextField()
    # Users who are allowed to run this job
    users = models.ManyToManyField(User, related_name='allowed_jobs', blank=True)
    # JSON field to store schedule configuration
    schedule_config = models.JSONField(default=dict, blank=True)
    cron_schedule = models.CharField(max_length=100, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name
    
    @property
    def has_schedule(self):
        """Check if the job has a schedule configuration"""
        return bool(self.schedule_config) or bool(self.cron_schedule)
    
    @property
    def schedule_type(self):
        """Get the type of schedule (cron or interval)"""
        # Check for legacy cron_schedule first for backward compatibility
        if self.cron_schedule:
            return 'cron'
        # Then check the JSON schedule_config
        elif 'cron' in self.schedule_config:
            return 'cron'
        elif 'interval' in self.schedule_config:
            return 'interval'
        return None

class JobExecution(models.Model):
    STATUS_CHOICES = [
        ('RUNNING', 'Running'),
        ('SUCCESS', 'Success'),
        ('FAILED', 'Failed'),
    ]

    job = models.ForeignKey(Job, on_delete=models.CASCADE, related_name='executions')
    # Can be null if run by the scheduler
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    timestamp_start = models.DateTimeField(auto_now_add=True)
    timestamp_end = models.DateTimeField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='RUNNING')
    output = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"{self.job.name} ({self.status}) at {self.timestamp_start}"

    class Meta:
        ordering = ['-timestamp_start']
