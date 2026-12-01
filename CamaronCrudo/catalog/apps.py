"""App configuration. The "catalog" app holds the whole business: menu, store, inventory and orders."""

from django.apps import AppConfig


class CatalogConfig(AppConfig):
    """Registers the app in INSTALLED_APPS (settings.py) with its name in the admin."""
    name = 'catalog'
    verbose_name = 'Catálogo'
