"""First-run setup and local launch. Uses an isolated environment inside this folder."""
import argparse
import hashlib
import os
from pathlib import Path
import secrets
import subprocess
import sys
import threading
import urllib.request
import venv
import webbrowser

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare-only', action='store_true')
    parser.add_argument('--no-browser', action='store_true')
    options = parser.parse_args()
    if not (3,12) <= sys.version_info[:2] < (3,15):
        raise SystemExit('Please install Python 3.12, 3.13, or 3.14.')
    runtime = ROOT / '.runtime'
    runtime.mkdir(exist_ok=True)
    interpreter = ROOT / '.venv' / ('Scripts/python.exe' if os.name == 'nt' else 'bin/python')
    if not interpreter.exists():
        print('Setting up your private Python environment...')
        venv.create(ROOT / '.venv', with_pip=True)
    fingerprint = hashlib.sha256((ROOT / 'requirements.txt').read_bytes()).hexdigest()
    stamp = runtime / 'installed-dependencies'
    if not stamp.exists() or stamp.read_text() != fingerprint:
        args = [str(interpreter), '-m', 'pip', 'install', '-r', str(ROOT / 'requirements.txt')]
        wheelhouse = ROOT / 'wheelhouse'
        if wheelhouse.is_dir() and sys.version_info[:2] == (3,14) and os.name == 'nt':
            args += ['--no-index', '--find-links', str(wheelhouse)]
            print('Installing the included offline Windows dependencies...')
        else:
            print('Installing dependencies from PyPI. Internet is needed for this first setup.')
        subprocess.run(args, check=True)
        stamp.write_text(fingerprint)
    env_path = ROOT / '.env'
    if not env_path.exists():
        content = (ROOT / '.env.example').read_text(encoding='utf-8')
        content = content.replace('replace-with-a-long-random-key', secrets.token_urlsafe(48))
        content = content.replace('DEBUG=True', 'DEBUG=False').replace('DEMO_MODE=False', 'DEMO_MODE=True')
        env_path.write_text(content, encoding='utf-8')
        print('Local demo configuration created. MySQL setup is explained in README.md.')
    for args in [('check',), ('migrate','--noinput'), ('collectstatic','--noinput')]:
        subprocess.run([str(interpreter), 'manage.py', *args], check=True)
    # Only seed shared demonstration passwords on a local database when explicitly in demo mode.
    subprocess.run([str(interpreter), 'scripts/prepare_local.py'], check=True)
    if options.prepare_only:
        print('SkillSwap setup complete.')
        return
    url = 'http://127.0.0.1:8020/'
    try:
        with urllib.request.urlopen(url+'health/', timeout=2) as response:
            if response.read().decode().strip() == 'skillswap:ok':
                print('SkillSwap is already running at '+url)
                if not options.no_browser: webbrowser.open(url)
                return
    except Exception:
        pass
    if not options.no_browser:
        def open_when_ready():
            import time
            for _ in range(40):
                try:
                    with urllib.request.urlopen(url+'health/', timeout=1) as response:
                        if response.read().decode().strip() == 'skillswap:ok':
                            webbrowser.open(url)
                            return
                except Exception: time.sleep(.25)
        threading.Thread(target=open_when_ready, daemon=True).start()
    print('\nSkillSwap: '+url+'\nKeep this window open. Press Ctrl+C to stop.\n')
    subprocess.run([str(interpreter), 'scripts/local_server.py'], check=True)

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nSkillSwap stopped.')
    except subprocess.CalledProcessError:
        raise SystemExit('Setup or server startup failed. Read the message above and see README.md troubleshooting.')
