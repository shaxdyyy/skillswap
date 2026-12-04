import os
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
import django
django.setup()
from django.conf import settings
from django.core.management import call_command
if settings.DEMO_MODE and not os.getenv('DATABASE_URL'):
    call_command('seed_demo', with_logins=True)
else:
    call_command('seed_demo', catalog_only=True)
