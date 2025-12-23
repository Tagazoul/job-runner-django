from django.core.management.base import BaseCommand
from django.apps import apps
from app.scheduler import setup_periodic_tasks

class Command(BaseCommand):
    help = 'Updates jobs from the JSON configuration file and sets up periodic tasks'

    def handle(self, *args, **options):
        self.stdout.write('Initializing jobs from configuration file...')
        try:
            app_config = apps.get_app_config('app') 
            app_config._initialize_jobs_from_config()
            
        except LookupError:
            self.stdout.write(self.style.ERROR("Could not find app config for label 'app'"))
            return

        # Set up periodic tasks in Celery Beat
        self.stdout.write('Setting up periodic tasks...')
        setup_periodic_tasks()
        
        self.stdout.write(self.style.SUCCESS('Successfully updated jobs and periodic tasks'))