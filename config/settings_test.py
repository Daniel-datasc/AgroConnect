"""Ajustes para pytest: mismas reglas de producción, salvo la redirección HTTPS."""
import os

os.environ.setdefault("SECRET_KEY", "clave-solo-para-pruebas-0123456789-abcdefghijklmnopqrstuvwxyz")

from config.settings import *  # noqa: E402,F401,F403

SECURE_SSL_REDIRECT = False
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]
