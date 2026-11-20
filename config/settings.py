"""
Configuración de desarrollo para el esqueleto SGR con Django 6.1.

Referencia: https://docs.djangoproject.com/en/6.1/ref/settings/
Esta base no está preparada para desplegarse en producción.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from django.core.management.utils import get_random_secret_key

from config.local_database import default_database_path

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent


# Solo el valor "1" activa el modo de desarrollo; no cargar archivos .env.
DEBUG = os.environ.get('DJANGO_DEBUG', '1') == '1'
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY', '').strip()
if not SECRET_KEY:
    if not DEBUG:
        raise ImproperlyConfigured(
            'Defina DJANGO_SECRET_KEY cuando DJANGO_DEBUG no sea 1.'
        )
    # Clave efímera por proceso: no utilizar para sesiones persistentes.
    SECRET_KEY = get_random_secret_key()

ALLOWED_HOSTS = [
    host.strip()
    for host in os.environ.get(
        'DJANGO_ALLOWED_HOSTS', 'localhost,127.0.0.1'
    ).split(',')
    if host.strip()
]


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'cuentas',
    'actividades',
    'agenda',
    'indicadores',
    'organizacion',
    'rest_framework',
    'rest_framework_simplejwt',
    'rest_framework_simplejwt.token_blacklist',
    'drf_spectacular',
    'api',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'cuentas.middleware.CapacidadPerfilMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

AUTH_USER_MODEL = 'cuentas.Usuario'


# Una base local compartida entre worktrees; no abrir la base del esqueleto.
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

try:
    nombre_base = (
        os.environ['DJANGO_DB_NAME'].strip()
        if 'DJANGO_DB_NAME' in os.environ
        else str(default_database_path(BASE_DIR))
    )
except ValueError as exc:
    raise ImproperlyConfigured(str(exc)) from exc
if not nombre_base:
    raise ImproperlyConfigured('DJANGO_DB_NAME no puede estar vacío.')
if nombre_base != ':memory:':
    nombre_base = Path(nombre_base)
    if not nombre_base.is_absolute():
        nombre_base = BASE_DIR / nombre_base
    if nombre_base.resolve() == (BASE_DIR / 'db.sqlite3').resolve():
        raise ImproperlyConfigured(
            'La base db.sqlite3 anterior está protegida; use una base nueva.'
        )

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': nombre_base,
        'TEST': {'NAME': ':memory:'},
    }
}


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]


# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'es-cl'

TIME_ZONE = 'America/Santiago'

USE_I18N = True

# DRF trae sus propias traducciones y algunas pisan las de Django (por ejemplo,
# "Este campo es requerido." en vez de "Este campo es obligatorio."). Esta carpeta
# tiene prioridad y devuelve a la web sus mensajes de siempre.
LOCALE_PATHS = [BASE_DIR / 'locale']

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = 'static/'

MEDIA_ROOT = BASE_DIR / 'media'


# Consola por defecto; activar SMTP explícitamente con credenciales externas.
# MAILERS utiliza OPTIONS en Django 6.1, no los ajustes EMAIL_HOST antiguos.
modo_correo = os.environ.get('DJANGO_MAIL_MODE', 'console')
if modo_correo not in {'console', 'smtp'}:
    raise ImproperlyConfigured('DJANGO_MAIL_MODE debe ser console o smtp.')
MAILERS = {'default': {'BACKEND': 'django.core.mail.backends.console.EmailBackend'}}
DEFAULT_FROM_EMAIL = os.environ.get('DJANGO_FROM_EMAIL', 'SGR <no-reply@localhost>')
if modo_correo == 'smtp':
    usuario_smtp = os.environ.get('DJANGO_SMTP_USER', '').strip()
    clave_smtp = os.environ.get('DJANGO_SMTP_PASSWORD', '')
    if not usuario_smtp or not clave_smtp:
        raise ImproperlyConfigured('Defina DJANGO_SMTP_USER y DJANGO_SMTP_PASSWORD para SMTP.')
    DEFAULT_FROM_EMAIL = os.environ.get('DJANGO_FROM_EMAIL', usuario_smtp)
    MAILERS = {'default': {
        'BACKEND': 'django.core.mail.backends.smtp.EmailBackend',
        'OPTIONS': {
            'host': os.environ.get('DJANGO_SMTP_HOST', 'smtp.gmail.com'),
            'port': int(os.environ.get('DJANGO_SMTP_PORT', '587')),
            'username': usuario_smtp,
            'password': clave_smtp,
            'use_tls': True,
            'timeout': 10,
        },
    }}

PASSWORD_RESET_TIMEOUT = 3600

# Quien llega sin sesión a una pantalla protegida va al acceso real (antes iba a /accounts/login/, que no existe).
LOGIN_URL = 'cuentas:login'


# API REST: todo protegido con JWT por defecto y respuestas solo en JSON.
# https://www.django-rest-framework.org/api-guide/settings/
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ],
    # 1) con token, 2) cuenta activa con rol válido, 3) capacidad del perfil (api/permisos.py).
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
        'api.permisos.PerfilVigente',
        'api.permisos.CapacidadPerfil',
    ],
    'DEFAULT_RENDERER_CLASSES': [
        'rest_framework.renderers.JSONRenderer',
    ],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'EXCEPTION_HANDLER': 'api.excepciones.manejar_errores',
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
    # Búsqueda con ?search=texto y orden con ?ordering=campo.
    'DEFAULT_FILTER_BACKENDS': [
        'rest_framework.filters.SearchFilter',
        'rest_framework.filters.OrderingFilter',
    ],
    # Límite de peticiones: frena la fuerza bruta sobre el token y el abuso de la API.
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '60/minute',
        'user': '600/minute',
        'token': '10/minute',
    },
}

# Token de acceso corto y de refresco más largo. Cada refresco entrega uno nuevo y
# el usado queda en lista negra; cambiar la contraseña invalida los tokens anteriores.
# https://django-rest-framework-simplejwt.readthedocs.io/en/latest/settings.html
from datetime import timedelta  # noqa: E402

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=15),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=1),
    'ROTATE_REFRESH_TOKENS': True,
    'BLACKLIST_AFTER_ROTATION': True,
    'CHECK_REVOKE_TOKEN': True,
    'AUTH_HEADER_TYPES': ('Bearer',),
    'UPDATE_LAST_LOGIN': True,
}

SPECTACULAR_SETTINGS = {
    'TITLE': 'API SGR',
    'DESCRIPTION': 'API REST del Sistema de Gestión de Requerimientos. '
                   'Pida un token en /api/token/ y péguelo en Authorize.',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': False,
    'SERVE_PERMISSIONS': ['rest_framework.permissions.AllowAny'],
    'COMPONENT_SPLIT_REQUEST': True,
    # Swagger recuerda el token al recargar la página (solo en el navegador de quien prueba).
    'SWAGGER_UI_SETTINGS': {'persistAuthorization': True},
    # Nombres claros para las opciones repetidas en actividades, solicitudes y evidencias.
    'ENUM_NAME_OVERRIDES': {
        'TipoGestionEnum': [('ejecucion', 'Ejecución'), ('preparacion', 'Preparación')],
        'BeneficiarioEnum': [('otro', 'Otra persona'), ('delegado', 'Delegado')],
    },
}
