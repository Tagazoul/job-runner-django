from django.test import TestCase, Client
from django.contrib.auth.models import User
from django.urls import reverse
from app.models import Job, JobExecution
import json
import os
from django.conf import settings

class JobRunnerTests(TestCase):
    
    def setUp(self):
        # Create a test user
        self.user = User.objects.create_user(username='testuser', password='testpassword')
        self.client = Client()
        self.client.login(username='testuser', password='testpassword')
        
        # Create test jobs
        self.job1 = Job.objects.create(
            name='test_job_1',
            server='localhost',
            ssh_user='testuser',
            ssh_key_path='/dev/null',
            command='echo "Test output"',
            cron_schedule='* * * * *'
        )
        self.job1.users.add(self.user)
        
        self.job2 = Job.objects.create(
            name='test_job_2',
            server='localhost',
            ssh_user='testuser',
            ssh_key_path='/dev/null',
            command='ls -la',
            schedule_config=json.dumps({
                'interval': {'seconds': 60}
            })
        )
        self.job2.users.add(self.user)
    
    def test_dashboard_access(self):
        """Test that authenticated users can access the dashboard"""
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Available Jobs')
        # Check that both test jobs are visible
        self.assertContains(response, 'test_job_1')
        self.assertContains(response, 'test_job_2')
    
    def test_job_history_access(self):
        """Test that authenticated users can access the job history"""
        response = self.client.get(reverse('job_history'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Job Execution History')
    
    def test_logout_functionality(self):
        """Test that the logout functionality works correctly"""
        # User should be logged in initially
        response = self.client.get(reverse('dashboard'))
        self.assertEqual(response.status_code, 200)
        
        # Logout the user
        response = self.client.get(reverse('logout'))
        # After logout, redirect to home page
        self.assertRedirects(response, '/')
        
        # Try to access dashboard after logout (should fail)
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(response, '/login/?next=/dashboard/')
    
    def test_job_triggering(self):
        """Test that job triggering works correctly"""
        # Since we can't actually execute SSH commands in tests,
        # we'll just check that the view returns a success response
        response = self.client.post(reverse('trigger_job', args=[self.job1.id]))
        self.assertEqual(response.status_code, 302)  # Should redirect back to dashboard
        
    def test_json_config_parsing(self):
        """Test that JSON configuration properties work correctly"""
        # Check job1 has schedule_type 'cron' for backward compatibility
        self.assertEqual(self.job1.schedule_type, 'cron')
        self.assertTrue(self.job1.has_schedule)
        
        # Check job2 has schedule_type 'interval'
        self.assertEqual(self.job2.schedule_type, 'interval')
        self.assertTrue(self.job2.has_schedule)
    
    def test_unauthenticated_access(self):
        """Test that unauthenticated users are redirected to login"""
        self.client.logout()
        response = self.client.get(reverse('dashboard'))
        self.assertRedirects(response, '/login/?next=/dashboard/')
    
    def test_job_execution_model(self):
        """Test JobExecution model creation and status tracking"""
        # Create a job execution
        execution = JobExecution.objects.create(
            job=self.job1,
            user=self.user,
            status='RUNNING',
            output='Starting job...'
        )
        
        # Verify the execution was created correctly
        self.assertEqual(execution.job, self.job1)
        self.assertEqual(execution.user, self.user)
        self.assertEqual(execution.status, 'RUNNING')
        
        # Update the execution status
        execution.status = 'SUCCESS'
        execution.output += '\nJob completed successfully!'
        execution.save()
        
        # Verify the update was applied
        updated_execution = JobExecution.objects.get(id=execution.id)
        self.assertEqual(updated_execution.status, 'SUCCESS')
        self.assertIn('Job completed successfully!', updated_execution.output)
