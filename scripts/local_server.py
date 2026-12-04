import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
from config.wsgi import application
from waitress import serve
serve(application, listen='127.0.0.1:8020', threads=6, ident='SkillSwap')
