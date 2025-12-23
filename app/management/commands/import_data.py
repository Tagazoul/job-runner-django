import csv
import json
import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.conf import settings
from app.models import Job

JOBS_JSON_FILE = settings.JOB_CONFIG_PATH if hasattr(settings, 'JOB_CONFIG_PATH') else os.path.join(settings.BASE_DIR, 'config_files', 'jobs.json')
PERMISSIONS_FILE = 'config_files/permissions.csv'
USERS_FILE = 'config_files/users.csv'

# Define a default password for new users (only as fallback if users.csv is not used)
DEFAULT_PASSWORD = 'DEFAULT_PASSWORD'

class Command(BaseCommand):
    help = 'Imports jobs and permissions from config_files CSVs'

    def handle(self, *args, **options):
        self.stdout.write("Starting data import...")

        # 1. Import Jobs from JSON only
        self.stdout.write(f"Importing jobs from {JOBS_JSON_FILE}...")
        try:
            with open(JOBS_JSON_FILE, 'r') as f:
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
                        'schedule_config': config.get('schedule', {})
                    }
                )
                if created:
                    self.stdout.write(self.style.SUCCESS(f"  Created job: {job_name}"))
                else:
                    self.stdout.write(f"  Updated job: {job_name}")
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"File not found: {JOBS_JSON_FILE}"))
            return
        except json.JSONDecodeError:
            self.stdout.write(self.style.ERROR(f"Invalid JSON format in {JOBS_JSON_FILE}"))
            return
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error importing jobs from JSON: {e}"))
            return
        
        # Set up periodic tasks in Celery Beat after importing jobs
        try:
            from app.scheduler import setup_periodic_tasks
            self.stdout.write("Setting up periodic tasks...")
            setup_periodic_tasks()
            self.stdout.write(self.style.SUCCESS("Successfully set up periodic tasks"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error setting up periodic tasks: {e}"))

        # 2. Import Users from users.csv
        self.stdout.write(f"\nImporting users from {USERS_FILE}...")
        try:
            with open(USERS_FILE, mode='r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    username = row['username']
                    password = row['pwd']
                    
                    # Find or create the user
                    user, user_created = User.objects.get_or_create(username=username)
                    
                    # Set the password using Django's built-in method
                    user.set_password(password)
                    
                    # Grant superuser access if the user is 'admin'
                    if username == 'admin':
                        user.is_superuser = True
                        user.is_staff = True
                        
                    user.save()
                    
                    if user_created:
                        if username == 'admin':
                            self.stdout.write(self.style.SUCCESS(
                                f"  Created superuser: {username} with provided password"
                            ))
                        else:
                            self.stdout.write(self.style.SUCCESS(
                                f"  Created user: {username} with provided password"
                            ))
                    else:
                        self.stdout.write(f"  Updated password for user: {username}")
        except FileNotFoundError:
            self.stdout.write(self.style.WARNING(f"File not found: {USERS_FILE}. Using default password for users created during permission import."))
        except KeyError as e:
            self.stdout.write(self.style.ERROR(f"Missing column in users.csv: {e}. Expected columns: username, pwd"))
            return
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error importing users: {e}"))
            return
            
        # 3. Import Permissions
        self.stdout.write(f"\nImporting permissions from {PERMISSIONS_FILE}...")
        try:
            with open(PERMISSIONS_FILE, mode='r') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    job_name = row['job_name']
                    username = row['username']

                    try:
                        # Find the job
                        job = Job.objects.get(name=job_name)
                        
                        try:
                            user = User.objects.get(username=username)
                            self.stdout.write(f"  Using existing user: {username}")
                        except User.DoesNotExist:
                            user = User.objects.create_user(username, password=DEFAULT_PASSWORD)
                            self.stdout.write(self.style.WARNING(
                                f"  Created user: {username} with default password (Password: {DEFAULT_PASSWORD})"
                            ))
                            
                        # Add the user to the job's permissions
                        job.users.add(user)
                        self.stdout.write(f"  Granted '{username}' access to '{job_name}'")

                    except Job.DoesNotExist:
                        self.stdout.write(self.style.WARNING(f"  Job '{job_name}' not found. Skipping permission."))
                    except Exception as e:
                        self.stdout.write(self.style.ERROR(f"  Error processing permission: {e}"))
        
        except FileNotFoundError:
            self.stdout.write(self.style.ERROR(f"File not found: {PERMISSIONS_FILE}"))
            return
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"Error importing permissions: {e}"))
            return

        self.stdout.write(self.style.SUCCESS("\nData import finished."))
