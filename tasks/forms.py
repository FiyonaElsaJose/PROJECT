from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import get_user_model
from .models import Project, Task, Comment

User = get_user_model()

class RegistrationForm(UserCreationForm):
    email = forms.EmailField(required=True)
    role = forms.ChoiceField(
        choices=[('MEMBER', 'Team Member'), ('MANAGER', 'Project Manager')],
        required=True,
        help_text="Project Managers can create projects and assign tasks. Team Members can view and progress tasks."
    )
    manager_passcode = forms.CharField(
        required=False,
        widget=forms.PasswordInput(attrs={'placeholder': 'Only required for Project Manager role'}),
        help_text="Passcode required to register as a Project Manager (Demo Code: Manager2026)"
    )
    profile_picture = forms.ImageField(required=False)
    bio = forms.CharField(widget=forms.Textarea(attrs={'rows': 3}), required=False)

    class Meta(UserCreationForm.Meta):
        model = User
        fields = UserCreationForm.Meta.fields + ('email', 'role', 'profile_picture', 'bio')

    def clean(self):
        cleaned_data = super().clean()
        role = cleaned_data.get('role')
        passcode = cleaned_data.get('manager_passcode')

        if role == 'MANAGER':
            if not passcode:
                self.add_error('manager_passcode', "A passcode is required to register as a Project Manager.")
            elif passcode != "Manager2026":
                self.add_error('manager_passcode', "Invalid Project Manager registration passcode.")
        return cleaned_data


class UserProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ['first_name', 'last_name', 'email', 'bio', 'profile_picture']
        widgets = {
            'bio': forms.Textarea(attrs={'rows': 3}),
        }


class ProjectForm(forms.ModelForm):
    class Meta:
        model = Project
        fields = ['title', 'description', 'members', 'status', 'due_date', 'attachment']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 4}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
            'members': forms.CheckboxSelectMultiple(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Only allow members who are not admins to be listed as project team members
        self.fields['members'].queryset = User.objects.filter(role='MEMBER')

    def clean(self):
        cleaned_data = super().clean()
        due_date = cleaned_data.get('due_date')
        if due_date:
            import datetime
            if due_date < datetime.date.today():
                self.add_error('due_date', "The project due date cannot be in the past.")
        return cleaned_data


class TaskForm(forms.ModelForm):
    class Meta:
        model = Task
        fields = ['title', 'description', 'assigned_to', 'status', 'priority', 'due_date', 'attachment']
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'due_date': forms.DateInput(attrs={'type': 'date'}),
        }

    def __init__(self, *args, **kwargs):
        project = kwargs.pop('project', None)
        self.project = project
        super().__init__(*args, **kwargs)
        if not self.project and self.instance and self.instance.pk:
            self.project = self.instance.project
            
        if self.project:
            # Only allow assigning to team members who are assigned to this project
            self.fields['assigned_to'].queryset = self.project.members.all()
        else:
            self.fields['assigned_to'].queryset = User.objects.filter(role='MEMBER')

    def clean(self):
        cleaned_data = super().clean()
        due_date = cleaned_data.get('due_date')
        if due_date:
            import datetime
            if due_date < datetime.date.today():
                self.add_error('due_date', "The task due date cannot be in the past.")
            if self.project and self.project.due_date and due_date > self.project.due_date:
                self.add_error('due_date', f"The task due date cannot be after the project's due date ({self.project.due_date}).")
        return cleaned_data


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['content', 'attachment']
        widgets = {
            'content': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Write a comment...', 'autocomplete': 'off', 'spellcheck': 'true'}),
            'attachment': forms.FileInput(attrs={'accept': '.pdf,.doc,.docx,.txt,.jpg,.jpeg,.png,.gif,.zip,.rar,.tar.gz,.py,.ipynb,.json'}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['content'].required = False

    def clean(self):
        cleaned_data = super().clean()
        content = cleaned_data.get('content')
        attachment = cleaned_data.get('attachment')
        if not content and not attachment:
            raise forms.ValidationError("You must enter a comment or attach a file.")
        return cleaned_data
