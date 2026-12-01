"""Project URLs (the entry point of every request).

/admin/     Django admin panel (catalog/admin.py)
/api/       the REST API (catalog/urls.py)
/api-auth/  login/logout pages of the browsable DRF API
/media/     uploaded images (only served like this while DEBUG = True)
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from catalog.views import ApiRoot

urlpatterns = [
    path('', ApiRoot.as_view()),
    path('admin/', admin.site.urls),
    path('api/', include('catalog.urls')),
    path('api-auth/', include('rest_framework.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
