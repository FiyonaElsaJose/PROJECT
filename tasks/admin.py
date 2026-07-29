from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, Project, Task, Comment

class CustomUserAdmin(UserAdmin):
    model = User
    list_display = ['username', 'email', 'role', 'is_staff', 'is_active']
    list_filter = ['role', 'is_staff', 'is_active']
    fieldsets = UserAdmin.fieldsets + (
        ('Profile Details', {'fields': ('role', 'profile_picture', 'bio')}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('Profile Details', {'fields': ('role', 'profile_picture', 'bio')}),
    )

class ProjectAdmin(admin.ModelAdmin):
    list_display = ['title', 'created_by', 'status', 'due_date', 'created_at']
    list_filter = ['status', 'due_date']
    search_fields = ['title', 'description']
    filter_horizontal = ('members',)

class TaskAdmin(admin.ModelAdmin):
    list_display = ['title', 'project', 'assigned_to', 'status', 'priority', 'due_date']
    list_filter = ['status', 'priority', 'due_date']
    search_fields = ['title', 'description']

class CommentAdmin(admin.ModelAdmin):
    list_display = ['author', 'task', 'created_at']
    search_fields = ['content']

admin.site.register(User, CustomUserAdmin)
admin.site.register(Project, ProjectAdmin)
admin.site.register(Task, TaskAdmin)
admin.site.register(Comment, CommentAdmin)
