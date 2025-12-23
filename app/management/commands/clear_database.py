from django.core.management.base import BaseCommand, CommandError
from app.models import Job, JobExecution
from django.contrib.auth.models import User

class Command(BaseCommand):
    help = 'Clears all data from the database (Jobs, JobExecutions, and user permissions)'

    def add_arguments(self, parser):
        # Add an optional --force or -f flag to bypass confirmation
        parser.add_argument('--force', '-f', action='store_true', help='Bypass confirmation prompt')
        parser.add_argument('--keep-users', action='store_true', help='Keep user accounts but remove job permissions')

    def handle(self, *args, **options):
        # Get counts for display
        job_count = Job.objects.count()
        job_execution_count = JobExecution.objects.count()
        user_count = User.objects.count()

        self.stdout.write(f"This will clear:")
        self.stdout.write(f"  - {job_count} Jobs")
        self.stdout.write(f"  - {job_execution_count} Job Executions")
        if not options['keep_users']:
            self.stdout.write(f"  - {user_count} User accounts")
        else:
            self.stdout.write(f"  - User permissions (keeping {user_count} user accounts)")
        self.stdout.write("")

        # Ask for confirmation unless --force is used
        if not options['force']:
            confirmation = input("Are you sure you want to continue? This action cannot be undone. (yes/no): ")
            if confirmation.lower() != 'yes':
                self.stdout.write(self.style.NOTICE("Operation cancelled."))
                return

        try:
            self.stdout.write("\nClearing database...")

            # Clear job executions first (foreign key dependency)
            self.stdout.write(f"  Deleting {job_execution_count} Job Executions...")
            JobExecution.objects.all().delete()

            # Clear jobs
            self.stdout.write(f"  Deleting {job_count} Jobs...")
            Job.objects.all().delete()

            # Clear users or just their permissions
            if not options['keep_users']:
                self.stdout.write(f"  Deleting {user_count} User accounts...")
                User.objects.all().delete()
            else:
                # Just clear job permissions
                self.stdout.write("  Clearing user job permissions...")
                for user in User.objects.all():
                    user.allowed_jobs.clear()

            self.stdout.write(self.style.SUCCESS("\nDatabase cleared successfully!"))

        except Exception as e:
            raise CommandError(f"Error clearing database: {e}")
