from django.urls import path
from .views import HealthView, OptimalRouteView

urlpatterns = [
    path("health/", HealthView.as_view(), name="health"),
    path("route/", OptimalRouteView.as_view(), name="optimal-route"),
]
