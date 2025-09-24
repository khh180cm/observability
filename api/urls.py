from django.urls import path
from . import views

urlpatterns = [
    path('health', views.health_check, name='health_check'),
    path('success', views.success_endpoint, name='success'),
    path('bad-request', views.bad_request_endpoint, name='bad_request'),
    path('server-error', views.server_error_endpoint, name='server_error'),
    path('random', views.random_response_endpoint, name='random'),
    path('slow', views.slow_endpoint, name='slow'),
    path('metrics', views.metrics_endpoint, name='metrics'),
    path('info', views.observability_info, name='info'),
]
