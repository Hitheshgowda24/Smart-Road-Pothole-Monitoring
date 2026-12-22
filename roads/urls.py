from django.urls import path
from . import views
urlpatterns = [
    path("health",views.health), path("auth/token",views.login),
    path("devices",views.devices), path("telemetry",views.telemetry),
    path("analytics",views.analytics),
]
