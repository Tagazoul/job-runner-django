from django.contrib import admin
from .models import Job, JobExecution

class JobExecutionInline(admin.TabularInline):
    model = JobExecution
    extra = 0
    readonly_fields = ('user', 'timestamp_start', 'timestamp_end', 'status', 'output')
    can_delete = False

@admin.register(Job)
class JobAdmin(admin.ModelAdmin):
    list_display = ('name', 'server', 'cron_schedule')
    search_fields = ('name', 'server', 'command')
    filter_horizontal = ('users',)
    inlines = [JobExecutionInline]

@admin.register(JobExecution)
class JobExecutionAdmin(admin.ModelAdmin):
    list_display = ('job', 'status', 'user', 'timestamp_start', 'timestamp_end')
    list_filter = ('status', 'job')
    readonly_fields = ('job', 'user', 'timestamp_start', 'timestamp_end', 'status', 'output')
