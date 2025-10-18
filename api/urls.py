from django.urls import path
from . import views

urlpatterns = [
    # Health and Info
    path('health', views.health_check, name='health_check'),
    path('info', views.observability_info, name='info'),

    # Basic test endpoints
    path('success', views.success_endpoint, name='success'),
    path('bad-request', views.bad_request_endpoint, name='bad_request'),
    path('server-error', views.server_error_endpoint, name='server_error'),
    path('random', views.random_response_endpoint, name='random'),
    path('slow', views.slow_endpoint, name='slow'),

    # Metrics
    path('metrics', views.metrics_endpoint, name='metrics'),

    # Distributed Tracing endpoints
    path('trace/order', views.trace_order_endpoint, name='trace_order'),
    path('trace/report', views.trace_report_endpoint, name='trace_report'),
    path('trace/cleanup', views.trace_cleanup_endpoint, name='trace_cleanup'),
    path('trace/complex', views.trace_complex_endpoint, name='trace_complex'),
]
