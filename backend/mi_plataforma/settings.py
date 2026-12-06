from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qsl, unquote, urlparse

from decouple import Csv, config
from django.core.exceptions import ImproperlyConfigured

# ─── Paths ────────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BASE_DIR.parent

# ─── Secret / Debug ───────────────────────────────────────────────────────────
# Seguro por defecto: si falta una variable en producción, la app NO arranca
# en modo inseguro. Para desarrollo local, poner DEBUG=True en el .env.
DEBUG = config("DEBUG", default=False, cast=bool)

SECRET_KEY = config("DJANGO_SECRET_KEY", default="")
if not SECRET_KEY:
    if DEBUG:
        SECRET_KEY = "django-insecure-solo-para-desarrollo-local"
    else:
        raise ImproperlyConfigured(
            "Falta DJANGO_SECRET_KEY. Defínela como variable de entorno "
            "(o usa DEBUG=True solo en desarrollo local)."
        )

ALLOWED_HOSTS = config(
    "DJANGO_ALLOWED_HOSTS",
    default="localhost,127.0.0.1,[::1]",
    cast=Csv(),
)

# ─── Installed Apps ───────────────────────────────────────────────────────────
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Auth / 2FA
    "django_otp",
    "django_otp.plugins.otp_totp",
    "django_otp.plugins.otp_static",
    "axes",

    # Apps del proyecto
    # ── Núcleo / dominio ──────────────────────────────────────────────────────
    "core",          # esquema 3NF canónico (managed=False) — fuente única del DDL
    # ── Apps de dominio / autenticación ───────────────────────────────────────
    "usuarios",      # autenticación, 2FA y dashboard
    "formulario",    # onboarding y evaluación inicial
    # ── Apps modulares (capa MVT, sin tablas propias — consumen `core`) ───────
    "calendario",    # calendario emocional mensual/semanal
    "recursos",      # catálogo de recursos de apoyo + servido de PDFs
    "historial",     # historial conductual y métricas de tendencia
]

# ─── Middleware ───────────────────────────────────────────────────────────────
# IMPORTANTE (ADR W-03):
#   - OTPMiddleware DEBE ir después de AuthenticationMiddleware.
#   - AxesMiddleware DEBE ir al final.
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    # Sirve /static/ fuera de Vercel (Docker local con DEBUG=False, etc.).
    # En Vercel los estáticos salen del CDN y este middleware casi no actúa.
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django_otp.middleware.OTPMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Gate de onboarding: fuerza /evaluacion-inicial/ en el primer ingreso.
    "usuarios.middleware.EvaluacionInicialRequiredMiddleware",
    "axes.middleware.AxesMiddleware",
]

ROOT_URLCONF = "mi_plataforma.urls"

# ─── Templates ────────────────────────────────────────────────────────────────
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [PROJECT_DIR / "frontend" / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# Vercel detecta Django por manage.py y busca el archivo que indica esta
# variable desde la RAÍZ del repo. vercel_wsgi.py (en la raíz) agrega backend/
# al path y carga la app. runserver también lo usa; Docker/gunicorn usa
# mi_plataforma.wsgi directamente (ver docker/django/Dockerfile).
WSGI_APPLICATION = "vercel_wsgi.application"

# ─── Database ─────────────────────────────────────────────────────────────────
# Dos formas de configurarla:
#   1. DATABASE_URL (producción / Supabase):
#        postgresql://USUARIO:CLAVE@HOST:PUERTO/BASE?sslmode=require
#      Si la clave tiene caracteres especiales (@ : / # ?), van codificados
#      en URL (por ejemplo @ -> %40).
#   2. Variables DB_* sueltas (Docker local, como antes).
def _database_from_url(url: str) -> dict:
    parsed = urlparse(url)
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": unquote(parsed.path.lstrip("/")) or "postgres",
        "USER": unquote(parsed.username or ""),
        "PASSWORD": unquote(parsed.password or ""),
        "HOST": parsed.hostname or "",
        "PORT": str(parsed.port or 5432),
        "OPTIONS": dict(parse_qsl(parsed.query)),
    }


_DATABASE_URL = config("DATABASE_URL", default="")
if _DATABASE_URL:
    _default_db = _database_from_url(_DATABASE_URL)
else:
    _default_db = {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DB_NAME", default="BD_MindMetrics"),
        "USER": config("DB_USER", default="postgres"),
        "PASSWORD": config("DB_PASSWORD", default="clave123"),
        "HOST": config("DB_HOST", default="db"),
        "PORT": config("DB_PORT", default="5432"),
        "OPTIONS": {},
    }

# En serverless cada instancia abre su conexión: no se reutilizan entre
# peticiones (0 = cerrar al terminar cada request).
_default_db["CONN_MAX_AGE"] = config("DB_CONN_MAX_AGE", default=0, cast=int)

# Pooler de Supabase en modo transacción (puerto 6543): no soporta
# prepared statements ni cursores del lado del servidor.
if _default_db["PORT"] == "6543" or config("DB_TRANSACTION_POOLER", default=False, cast=bool):
    _default_db["OPTIONS"]["prepare_threshold"] = None
    _default_db["DISABLE_SERVER_SIDE_CURSORS"] = True

DATABASES = {"default": _default_db}

# ─── Authentication backends ──────────────────────────────────────────────────
# django-axes debe ir PRIMERO para interceptar intentos fallidos.
AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",
    "django.contrib.auth.backends.ModelBackend",
]

AUTH_USER_MODEL = "usuarios.CustomUser"

# ─── Password hashers (Argon2 primero — recomendación OWASP 2024) ─────────────
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
     "OPTIONS": {"min_length": 10}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ─── django-otp ───────────────────────────────────────────────────────────────
OTP_TOTP_ISSUER = config("OTP_TOTP_ISSUER", default="MindMetrics")

# ─── django-axes ──────────────────────────────────────────────────────────────
AXES_FAILURE_LIMIT = config("AXES_FAILURE_LIMIT", default=5, cast=int)
AXES_COOLOFF_TIME = timedelta(
    minutes=config("AXES_COOLOFF_MINUTES", default=15, cast=int)
)
AXES_LOCKOUT_PARAMETERS = ["ip_address", "username"]
AXES_RESET_ON_SUCCESS = True
AXES_LOCKOUT_TEMPLATE = "locked_out.html"

# ─── Localización ─────────────────────────────────────────────────────────────
LANGUAGE_CODE = "es-co"
TIME_ZONE = "America/Bogota"
USE_I18N = True
USE_TZ = True

# ─── Login / Logout ───────────────────────────────────────────────────────────
LOGIN_URL = "login_step1"          # nombre de la URL (/login/), no la ruta
LOGIN_REDIRECT_URL = "/dashboard/"
LOGOUT_REDIRECT_URL = "/"

# ─── Static / Media ───────────────────────────────────────────────────────────
STATIC_URL = "/static/"
# Los PDF de backend/recursos/ NO van aquí: los sirve la vista
# descargar_recurso (con login). Si se agregan como estáticos, collectstatic
# publicaría también los .py de esa carpeta.
STATICFILES_DIRS = [
    PROJECT_DIR / "frontend" / "static",
]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ─── Sesión: expiración por inactividad (30 minutos) ─────────────────────────
SESSION_COOKIE_AGE = 1800          # 30 min en segundos
SESSION_SAVE_EVERY_REQUEST = True  # reinicia el contador con cada request
SESSION_EXPIRE_AT_BROWSER_CLOSE = False  # persiste aunque se cierre el tab

# ─── Correo ───────────────────────────────────────────────────────────────────
# Prioridad:
#   1. BREVO_API_KEY definida  -> API HTTP de Brevo (producción).
#   2. EMAIL_BACKEND definido  -> el que se indique (p. ej. SMTP).
#   3. Nada definido           -> consola: los correos se imprimen en la
#                                 terminal (desarrollo local, sin claves).
BREVO_API_KEY = config("BREVO_API_KEY", default="")
if BREVO_API_KEY:
    EMAIL_BACKEND = "anymail.backends.brevo.EmailBackend"
    ANYMAIL = {"BREVO_API_KEY": BREVO_API_KEY}
else:
    EMAIL_BACKEND = config(
        "EMAIL_BACKEND",
        default="django.core.mail.backends.console.EmailBackend",
    )
    EMAIL_HOST = config("EMAIL_HOST", default="smtp.gmail.com")
    EMAIL_PORT = config("EMAIL_PORT", default=587, cast=int)
    EMAIL_USE_TLS = config("EMAIL_USE_TLS", default=True, cast=bool)
    EMAIL_HOST_USER = config("EMAIL_USER", default="")
    EMAIL_HOST_PASSWORD = config("EMAIL_PASS", default="")

# Dirección emisora visible para el usuario. Debe ser una cuenta o un dominio
# que el proveedor de correo pueda autenticar (ver DEPLOY.md, sección Correo).
DEFAULT_FROM_EMAIL = config(
    "DEFAULT_FROM_EMAIL",
    default="Soporte MindMetrics <webmaster@localhost>",
)
SERVER_EMAIL = DEFAULT_FROM_EMAIL

# ─── HTTPS / proxies ──────────────────────────────────────────────────────────
# Vercel (y antes Nginx) termina el TLS y avisa con X-Forwarded-Proto.
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

# Producción en Vercel: https://*.vercel.app (y el dominio propio, si se usa).
CSRF_TRUSTED_ORIGINS = config("CSRF_TRUSTED_ORIGINS", default="", cast=Csv())

# ─── Seguridad (activa automáticamente cuando DEBUG=False) ───────────────────
if not DEBUG:
    SECURE_SSL_REDIRECT = config("SECURE_SSL_REDIRECT", default=True, cast=bool)
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    X_FRAME_OPTIONS = "DENY"

# ─── Logs ─────────────────────────────────────────────────────────────────────
# Todo a la consola (stdout), que es lo que Vercel muestra en "Logs".
# Sin esto, con DEBUG=False Django no imprime los errores 500.
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": config("LOG_LEVEL", default="INFO")},
    "loggers": {
        "django.request": {"handlers": ["console"], "level": "ERROR", "propagate": False},
    },
}
