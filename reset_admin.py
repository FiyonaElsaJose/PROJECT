#!/usr/bin/env python
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'collabflow.settings')
django.setup()

from tasks.models import User

# Create or update admin user
user = User.objects.filter(username='admin').first()
if user:
    user.set_password('admin123')
    user.save()
    print("Admin password updated to: admin123")
else:
    print("Admin user not found, creating new one...")
    User.objects.create_superuser('admin', 'admin@example.com', 'admin123')
    print("Admin user created with password: admin123")
