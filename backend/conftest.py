"""Configuración global de pytest.

Las tablas de dominio (usuario, evaluacion_inicial, ...) son managed=False:
Django no las crea al armar la base de pruebas. Aquí se crean con el mismo
SQL que usa producción, una sola vez por sesión de pruebas.
"""
import pytest
from django.core.management import call_command


@pytest.fixture(scope="session")
def django_db_setup(django_db_setup, django_db_blocker):
    with django_db_blocker.unblock():
        call_command("create_domain_tables")
