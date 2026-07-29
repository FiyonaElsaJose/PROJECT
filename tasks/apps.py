from django.apps import AppConfig

class TasksConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'tasks'

    def ready(self):
        import os
        # Only execute in the reload worker process to avoid double execution
        if os.environ.get('RUN_MAIN') == 'true':
            try:
                from django.core.management import call_command
                call_command('makemigrations', 'tasks', interactive=False)
                call_command('migrate', interactive=False)
                print("--- Inline database migrations completed successfully ---")
            except Exception as e:
                import sys
                print("Error running inline migrations:", e, file=sys.stderr)
