"""
Smart Job Portal — Root URL Configuration
All app routes are namespaced under /api/v1/
"""

from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from drf_spectacular.views import (
    SpectacularAPIView,
    SpectacularSwaggerView,
    SpectacularRedocView,
)

urlpatterns = [
    # Admin
    path('admin/', admin.site.urls),

    # ── API v1 ──────────────────────────────────────────────────────────
    path('api/v1/auth/',            include('apps.users.urls',           namespace='auth')),
    path('api/v1/jobs/',            include('apps.jobs.urls',            namespace='jobs')),
    path('api/v1/applications/',    include('apps.applications.urls',    namespace='applications')),
    path('api/v1/recommendations/', include('apps.recommendations.urls', namespace='recommendations')),

    # ── OpenAPI / Swagger Docs ───────────────────────────────────────────
    path('api/schema/',         SpectacularAPIView.as_view(),          name='schema'),
    path('api/docs/swagger/',   SpectacularSwaggerView.as_view(url_name='schema'), name='swagger-ui'),
    path('api/docs/redoc/',     SpectacularRedocView.as_view(url_name='schema'),   name='redoc'),
]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
