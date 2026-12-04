"""Vercel build: persistent migrations, catalogue/sample data, then static assets."""
import os
import subprocess
import sys

def run(*args):
    subprocess.run([sys.executable, 'manage.py', *args], check=True)

run('check', '--deploy', '--fail-level', 'ERROR')
run('migrate', '--noinput')
run('seed_demo' if os.getenv('SEED_SAMPLE_DATA', 'True') == 'True' else 'seed_demo',
    *([] if os.getenv('SEED_SAMPLE_DATA', 'True') == 'True' else ['--catalog-only']))
run('collectstatic', '--noinput')
