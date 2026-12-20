
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from dashboard import views as dashboard_views
from api.admin import custom_admin_site
from api import views
from api.views_turnstile import TurnstileChallengeView

urlpatterns = [
    path('', include('dashboard.urls')),
     path('terminator/', custom_admin_site.urls),
    path('api/', include('api.urls')),
    path('dashboard/', include('dashboard.urls')),
    path('turnstile/challenge/', TurnstileChallengeView.as_view(), name='turnstile_challenge'),


]

# Serve media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

