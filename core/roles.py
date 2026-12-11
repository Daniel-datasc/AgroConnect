"""Definición de roles: administrador (is_staff) y agricultor (usuario con perfil)."""


def es_admin(usuario):
    return bool(usuario and usuario.is_authenticated and usuario.is_staff)


def agricultor_de(usuario):
    # Si el usuario no tiene perfil, la relación inversa lanza un AttributeError.
    return getattr(usuario, "agricultor", None)
