from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import random
import time
from django.http import JsonResponse
from prometheus_client import Counter, Histogram, Gauge, generate_latest
import logging

# Prometheus 메트릭 정의
REQUEST_COUNT = Counter('django_requests_total', 'Total requests', ['method', 'endpoint', 'status'])
REQUEST_DURATION = Histogram('django_request_duration_seconds', 'Request duration')
ACTIVE_CONNECTIONS = Gauge('django_active_connections', 'Active connections')

logger = logging.getLogger(__name__)


@api_view(['GET'])
def health_check(request):
    """
    AWS 헬스체크용 간단한 헬스체크 API
    """
    return Response({
        'status': 'healthy',
        'timestamp': time.time(),
        'service': 'observability-api'
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
def success_endpoint(request):
    """
    200 OK 응답을 반환하는 테스트 API
    """
    REQUEST_COUNT.labels(method='GET', endpoint='/api/success', status='200').inc()
    
    with REQUEST_DURATION.time():
        time.sleep(random.uniform(0.1, 0.5))  # 100-500ms 지연
    
    return Response({
        'message': 'Success!',
        'status': 'ok',
        'data': {
            'random_number': random.randint(1, 100),
            'timestamp': time.time()
        }
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
def bad_request_endpoint(request):
    """
    400 Bad Request 응답을 반환하는 테스트 API
    """
    REQUEST_COUNT.labels(method='GET', endpoint='/api/bad-request', status='400').inc()
    
    with REQUEST_DURATION.time():
        time.sleep(random.uniform(0.2, 0.8))  # 200-800ms 지연
    
    return Response({
        'error': 'Bad Request',
        'message': 'This is a test bad request endpoint',
        'code': 'BAD_REQUEST_TEST'
    }, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
def server_error_endpoint(request):
    """
    500 Internal Server Error 응답을 반환하는 테스트 API
    """
    REQUEST_COUNT.labels(method='GET', endpoint='/api/server-error', status='500').inc()
    
    with REQUEST_DURATION.time():
        time.sleep(random.uniform(0.3, 1.0))  # 300ms-1s 지연
    
    return Response({
        'error': 'Internal Server Error',
        'message': 'This is a test server error endpoint',
        'code': 'SERVER_ERROR_TEST'
    }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def random_response_endpoint(request):
    """
    랜덤하게 200, 400, 500 응답을 반환하는 테스트 API
    """
    responses = [
        (status.HTTP_200_OK, {'message': 'Random success!'}),
        (status.HTTP_400_BAD_REQUEST, {'error': 'Random bad request!'}),
        (status.HTTP_500_INTERNAL_SERVER_ERROR, {'error': 'Random server error!'})
    ]
    
    response_status, response_data = random.choice(responses)
    status_code = str(response_status)
    
    REQUEST_COUNT.labels(method='GET', endpoint='/api/random', status=status_code).inc()
    
    with REQUEST_DURATION.time():
        time.sleep(random.uniform(0.1, 0.6))
    
    return Response(response_data, status=response_status)


@api_view(['GET'])
def slow_endpoint(request):
    """
    느린 응답을 반환하는 테스트 API (성능 모니터링용)
    """
    delay = random.uniform(5.0, 7.0)  # 5-7초 지연
    
    with REQUEST_DURATION.time():
        time.sleep(delay)
    
    REQUEST_COUNT.labels(method='GET', endpoint='/api/slow', status='200').inc()
    
    return Response({
        'message': 'Slow response completed',
        'delay_seconds': delay,
        'timestamp': time.time()
    }, status=status.HTTP_200_OK)


@api_view(['GET'])
def metrics_endpoint(request):
    """
    Prometheus 메트릭을 반환하는 엔드포인트
    """
    from django.http import HttpResponse
    return HttpResponse(generate_latest(), content_type='text/plain')


@api_view(['GET'])
def observability_info(request):
    """
    가관측성 프로젝트 정보를 반환하는 API
    """
    return Response({
        'project': 'Django Observability Toy Project',
        'description': 'Prometheus와 Grafana를 활용한 가관측성 테스트 프로젝트',
        'endpoints': {
            'health': '/api/health',
            'success': '/api/success',
            'bad_request': '/api/bad-request',
            'server_error': '/api/server-error',
            'random': '/api/random',
            'slow': '/api/slow',
            'metrics': '/api/metrics',
            'info': '/api/info'
        },
        'monitoring': {
            'prometheus': 'http://localhost:9090',
            'grafana': 'http://localhost:3000'
        }
    }, status=status.HTTP_200_OK)