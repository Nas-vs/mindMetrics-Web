"""Punto de entrada WSGI para Vercel.

El código Django vive en backend/, así que antes de cargar Django se agrega
esa carpeta al path (lo mismo que hace manage.py en local).
Vercel lo encuentra por WSGI_APPLICATION (settings.py) = "vercel_wsgi.application".
"""
import os
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "mi_plataforma.settings")

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
