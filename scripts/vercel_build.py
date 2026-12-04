"""Vercel build: persistent migrations, catalogue/sample data, then static assets."""
import os
import subprocess
import sys

def run(*args):
    subprocess.run([sys.executable, 'manage.py', *args], check=True)

run('check', '--deploy', '--fail-level', 'ERROR')
run('migrate', '--noinput')
seed_options = [] if os.getenv('SEED_SAMPLE_DATA', 'True') == 'True' else ['--catalog-only']
run('seed_demo', *seed_options)
run('collectstatic', '--noinput')
