from django.apps import AppConfig
import os
import json
from django.conf import settings

class AppConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'app'

    def ready(self):
        pass

    def _initialize_jobs_from_config(self):
        """
        Initialize jobs in the database from the JSON configuration file.
        This method will create/update jobs based on the config.
        """
        try:
            config_path = settings.JOB_CONFIG_PATH
            if not os.path.exists(config_path):
                print(f"Job configuration file not found at {config_path}")
                return

            # Import here to avoid circular imports
            from .models import Job
            from django.contrib.auth.models import User

            with open(config_path, 'r') as f:
                job_configs = json.load(f)

            for job_name, config in job_configs.items():
                # Create or update the job in the database
                job, created = Job.objects.update_or_create(
                    name=job_name,
                    defaults={
                        'server': config.get('server'),
                        'command': config.get('command'),
                        'ssh_user': config.get('ssh_user'),
                        'ssh_key_path': config.get('ssh_key_path'),
                        'schedule_config': json.dumps(config.get('schedule', {}))
                    }
                )
                if created:
                    print(f"Created job: {job_name}")
                else:
                    print(f"Updated job: {job_name}")

        except Exception as e:
            # This can happen if the database isn't migrated yet or config file is invalid
            print(f"Could not initialize jobs from config: {e}")
