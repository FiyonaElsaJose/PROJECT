from django.test import TestCase, Client
from django.urls import reverse
from django.core.files.uploadedfile import SimpleUploadedFile
from tasks.models import User, Project, Task, Comment

class CollabFlowTests(TestCase):
    def setUp(self):
        # Create users
        self.admin = User.objects.create_superuser(username='admin_test', email='admin@test.com', password='password123', role='ADMIN')
        self.manager = User.objects.create_user(username='manager_test', email='mgr@test.com', password='password123', role='MANAGER')
        self.other_manager = User.objects.create_user(username='other_mgr', email='mgr2@test.com', password='password123', role='MANAGER')
        self.member = User.objects.create_user(username='member_test', email='mem@test.com', password='password123', role='MEMBER')
        
        # Create Project
        self.project = Project.objects.create(
            title='Test Project',
            description='Test Project Description',
            created_by=self.manager
        )
        self.project.members.add(self.member)
        
        # Create Task
        self.task = Task.objects.create(
            project=self.project,
            title='Test Task',
            description='Test Task Description',
            assigned_to=self.member,
            created_by=self.manager
        )
        
        # Setup client
        self.client = Client()

    def test_comment_access_control(self):
        # Non-project member Project Manager tries to comment
        self.client.login(username='other_mgr', password='password123')
        url = reverse('comment_create', kwargs={'task_pk': self.task.pk})
        response = self.client.post(url, {'content': 'Hello from other mgr'})
        self.assertEqual(response.status_code, 403) # Forbidden
        
        # Project Member (Team Member) tries to comment
        self.client.login(username='member_test', password='password123')
        response = self.client.post(url, {'content': 'Hello from member'})
        self.assertEqual(response.status_code, 302) # Redirects back to task detail on success
        self.assertTrue(Comment.objects.filter(content='Hello from member', author=self.member).exists())

    def test_comment_form_validation_feedback(self):
        self.client.login(username='member_test', password='password123')
        url = reverse('comment_create', kwargs={'task_pk': self.task.pk})
        
        response = self.client.post(url, {'content': ''})
        self.assertEqual(response.status_code, 302)
        
        messages = list(response.wsgi_request._messages)
        self.assertTrue(any("You must enter a comment or attach a file." in m.message for m in messages))

    def test_task_status_update_requires_file_for_review(self):
        self.client.login(username='member_test', password='password123')
        url = reverse('task_status_update', kwargs={'pk': self.task.pk})
        
        # 1. Update status to REVIEW without attachment
        response = self.client.post(url, {'status': 'REVIEW'})
        self.assertEqual(response.status_code, 302)
        
        # Task status should still be TODO (default)
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, 'TODO')
        
        # Verify review file error message is displayed
        messages = list(response.wsgi_request._messages)
        self.assertTrue(any("A project deliverable file must be attached" in m.message for m in messages))
        
        # 2. Update status to REVIEW with attachment
        file_data = SimpleUploadedFile("project_code.zip", b"dummy zip content", content_type="application/zip")
        response = self.client.post(url, {'status': 'REVIEW', 'attachment': file_data})
        self.assertEqual(response.status_code, 302)
        
        # Task status should now be REVIEW
        self.task.refresh_from_db()
        self.assertEqual(self.task.status, 'REVIEW')
        self.assertTrue(self.task.attachment.name.endswith('.zip') or self.task.attachment.name.endswith('project_code.zip'))

    def test_attachment_only_comment_is_allowed(self):
        self.client.login(username='member_test', password='password123')
        url = reverse('comment_create', kwargs={'task_pk': self.task.pk})
        attachment = SimpleUploadedFile('note.txt', b'hello world', content_type='text/plain')

        response = self.client.post(url, {'attachment': attachment})

        self.assertEqual(response.status_code, 302)
        self.assertTrue(Comment.objects.filter(author=self.member, attachment__icontains='note').exists())

    def test_progress_counts_started_and_completed_tasks(self):
        Task.objects.create(project=self.project, title='In progress task', description='x', assigned_to=self.member, created_by=self.manager, status='IN_PROGRESS')
        Task.objects.create(project=self.project, title='Review task', description='x', assigned_to=self.member, created_by=self.manager, status='REVIEW')
        Task.objects.create(project=self.project, title='Done task', description='x', assigned_to=self.member, created_by=self.manager, status='DONE')

        self.assertEqual(self.project.progress_percentage, 56)

    def test_assignee_can_edit_task(self):
        self.client.login(username='member_test', password='password123')
        url = reverse('task_update', kwargs={'pk': self.task.pk})

        response = self.client.post(url, {
            'title': 'Updated Task Title',
            'description': 'Updated task description',
            'assigned_to': self.member.pk,
            'status': 'TODO',
            'priority': 'HIGH',
            'due_date': '',
        })

        self.assertEqual(response.status_code, 302)
        self.task.refresh_from_db()
        self.assertEqual(self.task.title, 'Updated Task Title')
