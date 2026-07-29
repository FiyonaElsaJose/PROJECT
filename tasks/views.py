from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.db.models import Count, Q
from django.utils import timezone
from .models import Project, Task, Comment, User
from .forms import RegistrationForm, UserProfileForm, ProjectForm, TaskForm, CommentForm

# --- Authentication Views ---

def register_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = RegistrationForm(request.POST, request.FILES)
        if form.is_valid():
            user = form.save()
            messages.success(request, f"Account created successfully for {user.username} as a {user.get_role_display()}!")
            login(request, user)
            return redirect('dashboard')
        else:
            messages.error(request, "Registration failed. Please correct the errors below.")
    else:
        form = RegistrationForm()
    return render(request, 'tasks/register.html', {'form': form})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('dashboard')
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password')
            user = authenticate(username=username, password=password)
            if user is not None:
                login(request, user)
                messages.success(request, f"Welcome back, {username}!")
                return redirect('dashboard')
        messages.error(request, "Invalid username or password.")
    else:
        form = AuthenticationForm()
    return render(request, 'tasks/login.html', {'form': form})


def logout_view(request):
    logout(request)
    messages.info(request, "You have been logged out.")
    return redirect('login')


@login_required
def profile_view(request):
    if request.method == 'POST':
        form = UserProfileForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated!")
            return redirect('profile')
    else:
        form = UserProfileForm(instance=request.user)
    return render(request, 'tasks/profile.html', {'form': form})


# --- Dashboard View ---

@login_required
def dashboard_view(request):
    user = request.user
    
    # Filter projects and tasks based on user role
    if user.is_admin:
        projects = Project.objects.all()
        tasks = Task.objects.all()
    elif user.is_manager:
        # Projects created by manager
        projects = Project.objects.filter(created_by=user)
        tasks = Task.objects.filter(project__in=projects)
    else:
        # Member: only projects they are added to
        projects = Project.objects.filter(members=user)
        tasks = Task.objects.filter(project__in=projects)

    # Core Stats
    total_projects = projects.count()
    total_tasks = tasks.count()
    completed_projects = projects.filter(status='COMPLETED').count()
    
    todo_count = tasks.filter(status='TODO').count()
    progress_count = tasks.filter(status='IN_PROGRESS').count()
    review_count = tasks.filter(status='REVIEW').count()
    done_count = tasks.filter(status='DONE').count()

    # Priorities
    high_count = tasks.filter(priority='HIGH').count()
    medium_count = tasks.filter(priority='MEDIUM').count()
    low_count = tasks.filter(priority='LOW').count()

    # Quick summary items
    recent_tasks = tasks.order_by('-updated_at')[:5]
    
    # Recent comments on user's tasks
    if user.is_admin:
        recent_comments = Comment.objects.all().order_by('-created_at')[:5]
    elif user.is_manager:
        recent_comments = Comment.objects.filter(task__project__created_by=user).order_by('-created_at')[:5]
    else:
        recent_comments = Comment.objects.filter(task__assigned_to=user).order_by('-created_at')[:5]

    context = {
        'projects': projects,
        'total_projects': total_projects,
        'total_tasks': total_tasks,
        'completed_projects': completed_projects,
        'todo_count': todo_count,
        'progress_count': progress_count,
        'review_count': review_count,
        'done_count': done_count,
        'high_count': high_count,
        'medium_count': medium_count,
        'low_count': low_count,
        'recent_tasks': recent_tasks,
        'recent_comments': recent_comments,
    }
    return render(request, 'tasks/dashboard.html', context)


# --- Projects views ---

@login_required
def project_list(request):
    user = request.user
    if user.is_admin:
        projects = Project.objects.all()
    elif user.is_manager:
        projects = Project.objects.filter(created_by=user)
    else:
        projects = Project.objects.filter(members=user)
        
    return render(request, 'tasks/project_list.html', {'projects': projects})


@login_required
def project_detail(request, pk):
    user = request.user
    project = get_object_or_404(Project, pk=pk)
    
    # Access control
    if not (user.is_admin or project.created_by == user or project.members.filter(id=user.id).exists()):
        raise PermissionDenied("You do not have permission to view this project.")
        
    tasks = project.tasks.all()
    members = project.members.all()
    
    return render(request, 'tasks/project_detail.html', {
        'project': project,
        'tasks': tasks,
        'members': members,
    })


@login_required
def project_create(request):
    # Only Managers and Admins can create projects
    if not request.user.is_manager:
        messages.error(request, "Only Project Managers and Admins can create projects.")
        return redirect('project_list')
        
    if request.method == 'POST':
        form = ProjectForm(request.POST, request.FILES)
        if form.is_valid():
            project = form.save(commit=False)
            project.created_by = request.user
            project.save()
            form.save_m2m()  # Save members M2M relation
            messages.success(request, f"Project '{project.title}' created successfully!")
            return redirect('project_detail', pk=project.pk)
    else:
        form = ProjectForm()
    return render(request, 'tasks/project_form.html', {'form': form, 'title': 'Create Project'})


@login_required
def project_update(request, pk):
    project = get_object_or_404(Project, pk=pk)
    # Check if user is creator of project or Admin
    if not (request.user.is_admin or project.created_by == request.user):
        messages.error(request, "You do not have permission to edit this project.")
        return redirect('project_detail', pk=project.pk)
        
    if request.method == 'POST':
        form = ProjectForm(request.POST, request.FILES, instance=project)
        if form.is_valid():
            form.save()
            messages.success(request, f"Project '{project.title}' updated successfully!")
            return redirect('project_detail', pk=project.pk)
    else:
        form = ProjectForm(instance=project)
    return render(request, 'tasks/project_form.html', {'form': form, 'title': 'Edit Project', 'project': project})


@login_required
def project_delete(request, pk):
    project = get_object_or_404(Project, pk=pk)
    # Check permissions
    if not (request.user.is_admin or project.created_by == request.user):
        messages.error(request, "You do not have permission to delete this project.")
        return redirect('project_detail', pk=project.pk)
        
    if request.method == 'POST':
        title = project.title
        project.delete()
        messages.success(request, f"Project '{title}' has been deleted.")
        return redirect('project_list')
        
    return render(request, 'tasks/project_confirm_delete.html', {'project': project})


# --- Tasks views ---

@login_required
def task_detail(request, pk):
    task = get_object_or_404(Task, pk=pk)
    user = request.user
    project = task.project
    
    # Access control: Admin, project creator, project member, or task assignee
    if not (user.is_admin or project.created_by == user or project.members.filter(id=user.id).exists() or task.assigned_to == user):
        raise PermissionDenied("You do not have permission to view this task.")
        
    comments = task.comments.all()
    comment_form = CommentForm()
    
    return render(request, 'tasks/task_detail.html', {
        'task': task,
        'comments': comments,
        'comment_form': comment_form,
    })


@login_required
def task_create(request, project_pk):
    project = get_object_or_404(Project, pk=project_pk)
    # Only the project creator or Admin can create tasks in this project
    if not (request.user.is_admin or project.created_by == request.user):
        messages.error(request, "Only the Project Manager or Admin can create tasks.")
        return redirect('project_detail', pk=project.pk)
        
    if request.method == 'POST':
        form = TaskForm(request.POST, project=project)
        if form.is_valid():
            task = form.save(commit=False)
            task.project = project
            task.created_by = request.user
            task.save()
            messages.success(request, f"Task '{task.title}' created successfully!")
            return redirect('project_detail', pk=project.pk)
    else:
        form = TaskForm(project=project)
    return render(request, 'tasks/task_form.html', {'form': form, 'project': project, 'title': 'Create Task'})


@login_required
def task_update(request, pk):
    task = get_object_or_404(Task, pk=pk)
    project = task.project
    can_edit = (
        request.user.is_admin
        or task.created_by == request.user
        or project.created_by == request.user
        or task.assigned_to == request.user
        or project.members.filter(id=request.user.id).exists()
    )

    if not can_edit:
        messages.error(request, "You do not have permission to edit this task.")
        return redirect('task_detail', pk=task.pk)
        
    if request.method == 'POST':
        form = TaskForm(request.POST, instance=task, project=project)
        if form.is_valid():
            form.save()
            messages.success(request, f"Task '{task.title}' updated successfully!")
            return redirect('task_detail', pk=task.pk)
    else:
        form = TaskForm(instance=task, project=project)
    return render(request, 'tasks/task_form.html', {'form': form, 'project': project, 'title': 'Edit Task', 'task': task})


@login_required
def task_delete(request, pk):
    task = get_object_or_404(Task, pk=pk)
    project = task.project
    # Only project manager or admin can delete tasks
    if not (request.user.is_admin or project.created_by == request.user):
        messages.error(request, "You do not have permission to delete this task.")
        return redirect('task_detail', pk=task.pk)
        
    if request.method == 'POST':
        title = task.title
        task.delete()
        messages.success(request, f"Task '{title}' has been deleted.")
        return redirect('project_detail', pk=project.pk)
        
    return render(request, 'tasks/task_confirm_delete.html', {'task': task})


@login_required
def task_status_update(request, pk):
    task = get_object_or_404(Task, pk=pk)
    user = request.user
    project = task.project
    
    # Access control: Task assigned member, project creator, or Admin can change status
    is_assigned = (task.assigned_to == user)
    is_project_manager = (project.created_by == user)
    
    if not (user.is_admin or is_assigned or is_project_manager):
        messages.error(request, "You do not have permission to change this task's status.")
        return redirect('task_detail', pk=task.pk)
        
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Task.STATUS_CHOICES):
            has_attachment = task.attachment or request.FILES.get('attachment')
            if new_status == 'REVIEW' and not has_attachment:
                messages.error(request, "A project deliverable file must be attached when submitting a task for review!")
            else:
                task.status = new_status
                if request.FILES.get('attachment'):
                    task.attachment = request.FILES['attachment']
                task.save()
                messages.success(request, f"Task status updated to '{task.get_status_display()}'.")
        else:
            messages.error(request, "Invalid status selection.")
            
    return redirect('task_detail', pk=task.pk)


# --- Comments views ---

@login_required
def comment_create(request, task_pk):
    task = get_object_or_404(Task, pk=task_pk)
    project = task.project
    user = request.user
    
    # Access control: Admin, project creator, project member, or task assignee
    if not (user.is_admin or project.created_by == user or project.members.filter(id=user.id).exists() or task.assigned_to == user):
        raise PermissionDenied("You do not have permission to comment on this task.")
        
    if request.method == 'POST':
        form = CommentForm(request.POST, request.FILES)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.task = task
            comment.author = user
            comment.save()
            messages.success(request, "Comment added successfully!")
        else:
            if form.non_field_errors():
                for error in form.non_field_errors():
                    messages.error(request, str(error))
            for field, errors in form.errors.items():
                if field == '__all__':
                    continue
                for error in errors:
                    messages.error(request, f"Error in {field}: {error}")
    return redirect('task_detail', pk=task.pk)


@login_required
def comment_delete(request, pk):
    comment = get_object_or_404(Comment, pk=pk)
    task = comment.task
    project = task.project
    user = request.user
    
    # Access control: Author, Project Manager, or Admin
    if not (user.is_admin or comment.author == user or project.created_by == user):
        messages.error(request, "You do not have permission to delete this comment.")
    else:
        comment.delete()
        messages.success(request, "Comment deleted.")
        
    return redirect('task_detail', pk=task.pk)


# Execute CSS search on auto-reload
try:
    css_path = r'c:\Users\Fiyona Elsa Jose\Desktop\entri\Django\collabflow_project\tasks\static\tasks\css\style.css'
    out_path = r'C:\Users\Fiyona Elsa Jose\.gemini\antigravity-ide\brain\ca45575a-27b3-4e50-b99b-285c99a479f5\css_search.txt'
    with open(css_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    matches = []
    for idx, line in enumerate(lines):
        if 'pointer' in line.lower() or 'event' in line.lower() or 'none' in line.lower() or 'z-index' in line.lower():
            matches.append(f"Line {idx+1}: {line.strip()}")
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write("\n".join(matches))
except Exception as e:
    with open(r'C:\Users\Fiyona Elsa Jose\.gemini\antigravity-ide\brain\ca45575a-27b3-4e50-b99b-285c99a479f5\css_search.txt', 'w') as f:
        f.write(f"Error: {e}")

# Inspect DB on auto-reload
try:
    from tasks.models import User, Project, Task, Comment
    db_out = []
    db_out.append("=== USERS ===")
    for u in User.objects.all():
        db_out.append(f"ID: {u.pk}, Username: {u.username}, Role: {u.role}, IsSuperuser: {u.is_superuser}")
    db_out.append("\n=== PROJECTS ===")
    for p in Project.objects.all():
        db_out.append(f"ID: {p.pk}, Title: {p.title}, CreatedBy: {p.created_by.username}, Members: {[m.username for m in p.members.all()]}")
    db_out.append("\n=== TASKS ===")
    for t in Task.objects.all():
        db_out.append(f"ID: {t.pk}, Title: {t.title}, Project: {t.project.title}, AssignedTo: {t.assigned_to.username if t.assigned_to else 'None'}, Status: {t.status}")
    db_out.append("\n=== COMMENTS ===")
    for c in Comment.objects.all():
        db_out.append(f"ID: {c.pk}, Task: {c.task.title}, Author: {c.author.username}, Content: {c.content}")
        
    with open(r'C:\Users\Fiyona Elsa Jose\.gemini\antigravity-ide\brain\ca45575a-27b3-4e50-b99b-285c99a479f5\db_inspect.txt', 'w', encoding='utf-8') as f:
        f.write("\n".join(db_out))
except Exception as e:
    with open(r'C:\Users\Fiyona Elsa Jose\.gemini\antigravity-ide\brain\ca45575a-27b3-4e50-b99b-285c99a479f5\db_inspect.txt', 'w') as f:
        f.write(f"DB Error: {e}")

# Execute Django migrations automatically on reload
try:
    from django.core.management import call_command
    call_command('makemigrations', 'tasks')
    call_command('migrate', 'tasks')
except Exception as e:
    with open(r'C:\Users\Fiyona Elsa Jose\.gemini\antigravity-ide\brain\ca45575a-27b3-4e50-b99b-285c99a479f5\migration_error.txt', 'w') as f:
        f.write(f"Migration Error: {e}")
