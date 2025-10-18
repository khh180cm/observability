from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
import random
import time
from django.http import JsonResponse
from prometheus_client import Counter, Histogram, Gauge, generate_latest
import logging
from opentelemetry import trace
from .tasks import process_order, cleanup_old_orders, generate_metrics_report

# Prometheus 메트릭 정의
REQUEST_COUNT = Counter('django_requests_total', 'Total requests', ['method', 'endpoint', 'status'])
REQUEST_DURATION = Histogram('django_request_duration_seconds', 'Request duration')
ACTIVE_CONNECTIONS = Gauge('django_active_connections', 'Active connections')

logger = logging.getLogger(__name__)
tracer = trace.get_tracer(__name__)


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
        'project': 'Django MELT Observability Project',
        'description': 'Metrics, Errors, Logs, Traces를 모두 추적하는 가관측성 프로젝트',
        'endpoints': {
            'health': '/api/health',
            'success': '/api/success',
            'bad_request': '/api/bad-request',
            'server_error': '/api/server-error',
            'random': '/api/random',
            'slow': '/api/slow',
            'metrics': '/api/metrics',
            'info': '/api/info',
            'trace/order': '/api/trace/order',
            'trace/report': '/api/trace/report',
            'trace/cleanup': '/api/trace/cleanup'
        },
        'monitoring': {
            'prometheus': 'http://localhost:9090',
            'grafana': 'http://localhost:3000',
            'tempo': 'http://localhost:3200',
            'loki': 'http://localhost:3100'
        },
        'stack': {
            'metrics': 'Prometheus',
            'logs': 'Loki + Promtail',
            'traces': 'Tempo + OpenTelemetry',
            'errors': 'Sentry (optional)',
            'visualization': 'Grafana'
        }
    }, status=status.HTTP_200_OK)


@api_view(['POST'])
def trace_order_endpoint(request):
    """
    분산 추적 테스트: 주문 처리
    API -> Celery -> Redis 플로우를 추적합니다.
    """
    with tracer.start_as_current_span("api_create_order") as span:
        order_id = request.data.get('order_id', f"ORD-{random.randint(1000, 9999)}")
        user_id = request.data.get('user_id', f"USER-{random.randint(100, 999)}")

        span.set_attribute("order.id", order_id)
        span.set_attribute("user.id", user_id)
        span.set_attribute("http.method", "POST")
        span.set_attribute("http.route", "/api/trace/order")

        logger.info(f"Received order creation request: {order_id}")

        try:
            # Async task 실행
            task = process_order.delay(order_id, user_id)

            # Trace ID 추가
            trace_id = format(trace.get_current_span().get_span_context().trace_id, '032x')

            REQUEST_COUNT.labels(method='POST', endpoint='/api/trace/order', status='202').inc()

            return Response({
                'message': 'Order processing started',
                'order_id': order_id,
                'user_id': user_id,
                'task_id': task.id,
                'trace_id': trace_id,
                'status': 'processing'
            }, status=status.HTTP_202_ACCEPTED)

        except Exception as e:
            span.set_attribute("error", True)
            span.add_event("exception", {
                "exception.type": type(e).__name__,
                "exception.message": str(e)
            })

            logger.error(f"Failed to process order {order_id}: {e}", exc_info=True)

            REQUEST_COUNT.labels(method='POST', endpoint='/api/trace/order', status='500').inc()

            return Response({
                'error': 'Failed to process order',
                'order_id': order_id,
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def trace_report_endpoint(request):
    """
    분산 추적 테스트: 메트릭 리포트 생성
    여러 span을 가진 복잡한 비동기 작업을 추적합니다.
    """
    with tracer.start_as_current_span("api_generate_report") as span:
        report_type = request.query_params.get('type', 'daily')

        span.set_attribute("report.type", report_type)
        span.set_attribute("http.method", "GET")
        span.set_attribute("http.route", "/api/trace/report")

        logger.info(f"Generating {report_type} report")

        try:
            # Async task 실행
            task = generate_metrics_report.delay(report_type)

            # Trace ID 추가
            trace_id = format(trace.get_current_span().get_span_context().trace_id, '032x')

            REQUEST_COUNT.labels(method='GET', endpoint='/api/trace/report', status='202').inc()

            return Response({
                'message': 'Report generation started',
                'report_type': report_type,
                'task_id': task.id,
                'trace_id': trace_id,
                'status': 'processing'
            }, status=status.HTTP_202_ACCEPTED)

        except Exception as e:
            span.set_attribute("error", True)
            span.add_event("exception", {
                "exception.type": type(e).__name__,
                "exception.message": str(e)
            })

            logger.error(f"Failed to generate report: {e}", exc_info=True)

            REQUEST_COUNT.labels(method='GET', endpoint='/api/trace/report', status='500').inc()

            return Response({
                'error': 'Failed to generate report',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['POST'])
def trace_cleanup_endpoint(request):
    """
    분산 추적 테스트: 정리 작업
    스케줄된 작업을 수동으로 트리거합니다.
    """
    with tracer.start_as_current_span("api_trigger_cleanup") as span:
        span.set_attribute("http.method", "POST")
        span.set_attribute("http.route", "/api/trace/cleanup")

        logger.info("Triggering cleanup task")

        try:
            # Async task 실행
            task = cleanup_old_orders.delay()

            # Trace ID 추가
            trace_id = format(trace.get_current_span().get_span_context().trace_id, '032x')

            REQUEST_COUNT.labels(method='POST', endpoint='/api/trace/cleanup', status='202').inc()

            return Response({
                'message': 'Cleanup task started',
                'task_id': task.id,
                'trace_id': trace_id,
                'status': 'processing'
            }, status=status.HTTP_202_ACCEPTED)

        except Exception as e:
            span.set_attribute("error", True)
            span.add_event("exception", {
                "exception.type": type(e).__name__,
                "exception.message": str(e)
            })

            logger.error(f"Failed to trigger cleanup: {e}", exc_info=True)

            REQUEST_COUNT.labels(method='POST', endpoint='/api/trace/cleanup', status='500').inc()

            return Response({
                'error': 'Failed to trigger cleanup',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


@api_view(['GET'])
def trace_complex_endpoint(request):
    """
    분산 추적 테스트: 복잡한 플로우
    API 호출 -> 외부 API 호출 -> DB 조회 -> Cache 업데이트를 시뮬레이션합니다.
    """
    with tracer.start_as_current_span("api_complex_operation") as span:
        span.set_attribute("http.method", "GET")
        span.set_attribute("http.route", "/api/trace/complex")

        logger.info("Starting complex operation")

        try:
            # Step 1: External API call simulation
            with tracer.start_as_current_span("external_api_call") as external_span:
                external_span.set_attribute("api.endpoint", "https://api.example.com/data")
                time.sleep(random.uniform(0.1, 0.3))
                logger.info("External API called")

            # Step 2: Database query simulation
            with tracer.start_as_current_span("database_query") as db_span:
                db_span.set_attribute("db.system", "sqlite")
                db_span.set_attribute("db.statement", "SELECT * FROM orders")
                time.sleep(random.uniform(0.2, 0.5))
                logger.info("Database queried")

            # Step 3: Cache update simulation
            with tracer.start_as_current_span("cache_update") as cache_span:
                cache_span.set_attribute("cache.system", "redis")
                cache_span.set_attribute("cache.key", "complex_result")
                time.sleep(random.uniform(0.1, 0.2))
                logger.info("Cache updated")

            # Trace ID 추가
            trace_id = format(trace.get_current_span().get_span_context().trace_id, '032x')

            REQUEST_COUNT.labels(method='GET', endpoint='/api/trace/complex', status='200').inc()

            return Response({
                'message': 'Complex operation completed',
                'trace_id': trace_id,
                'steps_completed': 3,
                'result': {
                    'external_api': 'success',
                    'database': 'success',
                    'cache': 'success'
                }
            }, status=status.HTTP_200_OK)

        except Exception as e:
            span.set_attribute("error", True)
            span.add_event("exception", {
                "exception.type": type(e).__name__,
                "exception.message": str(e)
            })

            logger.error(f"Complex operation failed: {e}", exc_info=True)

            REQUEST_COUNT.labels(method='GET', endpoint='/api/trace/complex', status='500').inc()

            return Response({
                'error': 'Complex operation failed',
                'message': str(e)
            }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)