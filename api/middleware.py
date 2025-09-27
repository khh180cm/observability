import json
import logging
import time
import uuid
from django.utils.deprecation import MiddlewareMixin
import user_agents

logger = logging.getLogger('api_requests')

class APILoggingMiddleware(MiddlewareMixin):
    """
    API 요청/응답을 상세하게 로깅하는 미들웨어
    """
    
    def process_request(self, request):
        # 요청 시작 시간 기록
        request.start_time = time.time()
        request.request_id = str(uuid.uuid4())
        
        # User-Agent 파싱
        user_agent_string = request.META.get('HTTP_USER_AGENT', '')
        user_agent = user_agents.parse(user_agent_string)
        
        # 클라이언트 IP 추출
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            client_ip = x_forwarded_for.split(',')[0]
        else:
            client_ip = request.META.get('REMOTE_ADDR', '')
        
        # 요청 본문 읽기 (POST/PUT/PATCH 요청)
        request_body = ''
        if request.method in ['POST', 'PUT', 'PATCH']:
            try:
                if hasattr(request, '_body'):
                    request_body = request._body.decode('utf-8')
                else:
                    request_body = request.body.decode('utf-8')
            except:
                request_body = '[Unable to decode]'
        
        # 안전한 헤더 정보 추출 (JSON 직렬화 가능한 것만)
        safe_headers = {}
        for key, value in request.META.items():
            if isinstance(value, (str, int, float, bool)) or value is None:
                safe_headers[key] = value
        
        # 요청 정보 로깅
        request_info = {
            'request_id': request.request_id,
            'user_id': getattr(request, 'user', None) and getattr(request.user, 'id', None) if getattr(request, 'user', None) and getattr(request.user, 'is_authenticated', False) else None,
            'username': getattr(request, 'user', None) and getattr(request.user, 'username', None) if getattr(request, 'user', None) and getattr(request.user, 'is_authenticated', False) else None,
            'timestamp': time.time(),
            'method': request.method,
            'path': request.path,
            'query_params': dict(request.GET),
            'headers': safe_headers,
            'client_ip': client_ip,
            'user_agent': {
                'raw': user_agent_string,
                'browser': user_agent.browser.family if user_agent.browser else None,
                'browser_version': user_agent.browser.version_string if user_agent.browser else None,
                'os': user_agent.os.family if user_agent.os else None,
                'os_version': user_agent.os.version_string if user_agent.os else None,
                'device': user_agent.device.family if user_agent.device else None,
                'device_brand': user_agent.device.brand if user_agent.device else None,
                'device_model': user_agent.device.model if user_agent.device else None,
                'is_mobile': user_agent.is_mobile,
                'is_tablet': user_agent.is_tablet,
                'is_pc': user_agent.is_pc,
                'is_bot': user_agent.is_bot,
            },
            'request_body': request_body if request_body else None,
        }
        
        try:
            logger.info(f"API_REQUEST: {json.dumps(request_info, ensure_ascii=False)}")
        except (TypeError, ValueError) as e:
            logger.error(f"API_REQUEST logging error: {e}")
            # 간단한 로그로 대체
            logger.info(f"API_REQUEST: {request.method} {request.path} - {client_ip}")
        
        return None
    
    def process_response(self, request, response):
        # 응답 시간 계산
        response_time = time.time() - getattr(request, 'start_time', time.time())
        
        # 응답 본문 추출
        response_body = ''
        if hasattr(response, 'content'):
            try:
                response_body = response.content.decode('utf-8')
            except:
                response_body = '[Unable to decode]'
        
        # 안전한 응답 헤더 정보 추출
        safe_response_headers = {}
        for key, value in response.items():
            if isinstance(value, (str, int, float, bool)) or value is None:
                safe_response_headers[key] = value
        
        # 응답 정보 로깅
        response_info = {
            'request_id': getattr(request, 'request_id', 'unknown'),
            'timestamp': time.time(),
            'status_code': response.status_code,
            'response_time_ms': round(response_time * 1000, 2),
            'response_body': response_body if response_body else None,
            'response_headers': safe_response_headers,
        }
        
        try:
            logger.info(f"API_RESPONSE: {json.dumps(response_info, ensure_ascii=False)}")
        except (TypeError, ValueError) as e:
            logger.error(f"API_RESPONSE logging error: {e}")
            # 간단한 로그로 대체
            logger.info(f"API_RESPONSE: {response.status_code} - {round(response_time * 1000, 2)}ms")
        
        return response
