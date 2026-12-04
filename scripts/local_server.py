import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
os.environ.setdefault('DJANGO_SETTINGS_MODULE','config.settings')
from config.wsgi import application
from socketserver import ThreadingMixIn
from wsgiref.simple_server import make_server, WSGIServer

class LocalDemoServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True
    allow_reuse_address = True

print('SkillSwap local demo is starting at http://127.0.0.1:8020/', flush=True)
with make_server('127.0.0.1', 8020, application, server_class=LocalDemoServer) as server:
    print('Ready. Open http://127.0.0.1:8020/ — press Ctrl+C to stop.', flush=True)
    server.serve_forever()
