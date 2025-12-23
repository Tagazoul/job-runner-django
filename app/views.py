from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib.auth import logout as auth_logout
from django.contrib import messages
from django.core.paginator import Paginator
from .models import Job, JobExecution
from .tasks import execute_ssh_job

def home(request):
    # Simple home page that doesn't require authentication
    return render(request, 'home.html', {})

@login_required
def dashboard(request):
    # Get all jobs this user is allowed to run
    allowed_jobs = request.user.allowed_jobs.all()
    context = {
        'jobs': allowed_jobs
    }
    return render(request, 'dashboard.html', context)

@login_required
def trigger_job(request, job_id):
    try:
        # Check if the user has permission for this job
        job = request.user.allowed_jobs.get(id=job_id)
    except Job.DoesNotExist:
        messages.error(request, "You do not have permission to run this job.")
        return redirect('dashboard')

    if request.method == 'POST':
        try:
            # Call the Celery task directly to run immediately
            execute_ssh_job.delay(job.id, request.user.id)
            messages.success(request, f"Job '{job.name}' has been triggered.")
        except Exception as e:
            messages.error(request, f"Error triggering job: {str(e)}")
        
        return redirect('dashboard')

    # If not POST, just redirect
    return redirect('dashboard')

@login_required
def logout(request):
    # Custom logout view to ensure proper logout functionality
    auth_logout(request)
    messages.success(request, "You have been successfully logged out.")
    return redirect('/')

@login_required
def job_history(request):
    # Get IDs of jobs the user is allowed to see
    allowed_job_ids = request.user.allowed_jobs.values_list('id', flat=True)
    
    # Filter executions based on those job IDs
    executions_queryset = JobExecution.objects.filter(job_id__in=allowed_job_ids)
    
    # Apply job name filter if provided
    job_name_filter = request.GET.get('job_name', '')
    if job_name_filter:
        executions_queryset = executions_queryset.filter(job__name__icontains=job_name_filter)
    
    # Set up pagination with 50 items per page
    paginator = Paginator(executions_queryset, 50)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Get all allowed jobs for the filter dropdown
    allowed_jobs = request.user.allowed_jobs.all()
    
    context = {
        'page_obj': page_obj,
        'job_name_filter': job_name_filter,
        'allowed_jobs': allowed_jobs
    }
    return render(request, 'history.html', context)
