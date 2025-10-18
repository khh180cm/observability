# Django AWS MELT Observability Project

Django + **AWS ADOT Collector** + CloudWatch + X-Ray를 활용한 **MELT (Metrics, Errors, Logs, Traces)** 가관측성 프로젝트

## 🎯 프로젝트 소개

MAU 20만, 회원수 66만명 규모의 쇼핑 서비스를 위한 AWS 기반 프로덕션급 가관측성 스택입니다.

### MELT Stack (AWS Architecture)

- **M (Metrics)**: CloudWatch Metrics via ADOT Collector - 시스템 메트릭 수집 및 모니터링
- **E (Errors)**: CloudWatch Logs Insights - 에러 추적 및 분석
- **L (Logs)**: CloudWatch Logs via ADOT Collector - 중앙화된 로그 수집 및 검색
- **T (Traces)**: AWS X-Ray via ADOT Collector - 분산 추적 및 성능 분석

### 주요 특징

- ✅ **단일 ADOT Collector 사이드카**로 MELT 전체 수집 (7개 컨테이너 → 4개로 간소화)
- ✅ OpenTelemetry 표준 유지 (Django 코드 수정 없음)
- ✅ AWS 네이티브 통합 (CloudWatch, X-Ray)
- ✅ 로컬 스토리지 제거 (모든 데이터 AWS로 전송)
- ✅ 분산 추적을 통한 API → Celery → Redis 플로우 추적
- ✅ ElastiCache + Celery로 프로덕션 준비 완료

## 🚀 빠른 시작

### 1. 환경 설정

```bash
# 저장소 클론
git clone <repository-url>
cd observability

# 환경변수 파일 생성
cp env.example .env

# .env 파일에서 필수 환경변수 설정
# SECRET_KEY=your-secret-key (필수)
# AWS_ACCESS_KEY_ID=your-access-key (AWS 자격 증명)
# AWS_SECRET_ACCESS_KEY=your-secret-key (AWS 자격 증명)
# AWS_REGION=ap-northeast-2 (서울 리전)
```

**참고**: 프로덕션에서는 환경변수 대신 IAM Role을 사용하세요.

### 2. 도커 컴포즈로 실행

```bash
# 간소화된 스택 실행 (Django + ADOT Collector + Redis + Celery)
docker-compose -f docker-compose.local.yml -p observability-local up --build
```

### 3. 서비스 접속

**로컬 개발 환경:**
- **Django API**: http://localhost:8000
- **Redis**: localhost:6379
- **ADOT Collector**: localhost:4318 (OTLP HTTP)

**AWS 콘솔:**
- **CloudWatch Logs**: https://console.aws.amazon.com/cloudwatch/home?region=ap-northeast-2#logsV2:log-groups/log-group/$252Faws$252Fobservability$252Fdjango
- **CloudWatch Metrics**: https://console.aws.amazon.com/cloudwatch/home?region=ap-northeast-2#metricsV2:graph=~();namespace=~'Observability*2fDjango
- **X-Ray Service Map**: https://console.aws.amazon.com/xray/home?region=ap-northeast-2#/service-map

## 📊 API 엔드포인트

### 기본 정보

- **GET** `/api/info` - 프로젝트 정보 및 MELT 스택 상태
- **GET** `/api/health` - 헬스체크 엔드포인트

### 기본 테스트 엔드포인트

- **GET** `/api/success` - 200 OK 응답 (100-500ms 지연)
- **GET** `/api/bad-request` - 400 Bad Request 응답
- **GET** `/api/server-error` - 500 Internal Server Error 응답
- **GET** `/api/random` - 랜덤 200/400/500 응답
- **GET** `/api/slow` - 느린 응답 (5-7초 지연)

### 분산 추적 테스트 엔드포인트

- **POST** `/api/trace/order` - 주문 처리 (API → Celery → Redis 플로우)
  ```bash
  curl -X POST http://localhost:8000/api/trace/order \
    -H "Content-Type: application/json" \
    -d '{"order_id": "ORD-1234", "user_id": "USER-567"}'
  ```

- **GET** `/api/trace/report?type=daily` - 메트릭 리포트 생성 (복잡한 비동기 작업)
  ```bash
  curl http://localhost:8000/api/trace/report?type=daily
  ```

- **POST** `/api/trace/cleanup` - 정리 작업 트리거
  ```bash
  curl -X POST http://localhost:8000/api/trace/cleanup
  ```

- **GET** `/api/trace/complex` - 복잡한 다단계 작업 (외부 API → DB → Cache)
  ```bash
  curl http://localhost:8000/api/trace/complex
  ```

### 메트릭

- **GET** `/api/metrics` - Prometheus 메트릭 엔드포인트

## 🔍 AWS에서 데이터 탐색하기

### CloudWatch Logs에서 로그 검색

```
# CloudWatch Logs Insights 쿼리 예시
fields @timestamp, @message
| filter @message like /ERROR/
| sort @timestamp desc
| limit 100

# Trace ID로 로그 검색
fields @timestamp, trace_id, method, path, status_code, response_time_ms
| filter trace_id = "your-trace-id-here"
| sort @timestamp asc
```

### X-Ray에서 Trace 분석

1. API 호출 후 응답에서 `trace_id` 확인
2. AWS X-Ray 콘솔 → Traces 메뉴
3. 필터: `annotation.trace_id = "your-trace-id"`
4. Service Map에서 전체 플로우 시각화:
   - API → Celery → Redis 경로 확인
   - 각 Span의 duration 분석
   - 에러 발생 지점 확인

### CloudWatch Metrics 대시보드

1. CloudWatch → Dashboards → Create dashboard
2. 추천 위젯:
   - `Observability/Django` namespace의 모든 메트릭
   - Django request count, duration, error rate
   - Celery task metrics

## 📈 통합 대시보드 (Amazon Managed Grafana)

AWS에 흩어진 MELT 데이터를 **하나의 대시보드**에서 시각화할 수 있습니다.

### 옵션 1: AWS CloudWatch ServiceLens (무료)
- AWS Console에 내장된 통합 뷰
- 추가 설정 없이 바로 사용 가능
- Service Map으로 서비스 의존성 시각화
- [AWS Console → CloudWatch → ServiceLens](https://console.aws.amazon.com/cloudwatch/home?region=ap-northeast-2#servicelens:/)

### 옵션 2: Amazon Managed Grafana (권장) ⭐

**특징**:
- CloudWatch Metrics, Logs, X-Ray를 **단일 대시보드**에 통합
- 커스터마이징 가능한 시각화
- 알림 및 공유 기능
- 90일 무료 체험 (최대 5명)

**비용**:
- Editor: $9/월 (대시보드 생성/수정)
- Viewer: $5/월 (조회만)
- 소규모 팀 기준 월 $9~$30

**설정 방법**:
1. [상세 설정 가이드](./docs/GRAFANA_SETUP.md) 참고
2. Amazon Managed Grafana 워크스페이스 생성
3. CloudWatch & X-Ray 데이터 소스 연결
4. 제공된 대시보드 템플릿 임포트: `grafana/dashboards/melt-unified-dashboard.json`

**대시보드 구성**:
- **Service Overview**: 전체 요청 수, 평균 응답 시간, 에러율, 활성 연결
- **Metrics**: 요청 수 추이, 응답 시간 백분위수 (p50/p90/p99)
- **Logs**: 실시간 에러 로그, 느린 요청 (> 1초)
- **Traces**: X-Ray Service Map, Trace 타임라인
- **Celery & Redis**: 비동기 작업 통계, 캐시 성능

더 많은 쿼리 예시: [CloudWatch Logs Insights 쿼리 모음](./grafana/queries/logs-insights-queries.md)

## 🧪 테스트 시나리오

### 1. 분산 추적 테스트

```bash
# 주문 생성 (trace_id 확인)
curl -X POST http://localhost:8000/api/trace/order \
  -H "Content-Type: application/json" \
  -d '{"order_id": "ORD-9999", "user_id": "USER-123"}'

# 응답 예시:
# {
#   "trace_id": "a1b2c3d4e5f6...",
#   "task_id": "...",
#   "status": "processing"
# }

# AWS X-Ray에서 trace_id로 검색하여 전체 플로우 확인:
# API Request → Celery Task → Redis Operations
```

### 2. 에러 추적 테스트

```bash
# 서버 에러 발생
curl http://localhost:8000/api/server-error

# CloudWatch Logs Insights에서 로그 확인:
fields @timestamp, @message, trace_id, status_code
| filter status_code = 500
| sort @timestamp desc
```

### 3. 성능 분석

```bash
# 느린 요청 실행
curl http://localhost:8000/api/slow

# AWS X-Ray에서 분석:
# - Trace Map: Span duration으로 병목 지점 확인
# - 응답 시간 히스토그램 분석

# CloudWatch Logs Insights:
fields @timestamp, path, response_time_ms
| filter response_time_ms > 5000
| sort response_time_ms desc
```

### 4. 부하 테스트

```bash
# Apache Bench로 부하 생성
ab -n 1000 -c 50 http://localhost:8000/api/random

# CloudWatch에서 실시간 모니터링:
# - Request rate (Metrics)
# - Error rate (Metrics)
# - Log volume (Logs)
# - X-Ray trace sampling rate
```

## 📦 기술 스택

### Backend
- Django 5.0.1
- Django REST Framework 3.14.0
- Celery 5.3.4
- Redis 5.0.1

### Observability (AWS-Based)
- **ADOT Collector**: AWS Distro for OpenTelemetry (단일 사이드카 패턴)
- **Metrics**: CloudWatch Metrics (django-prometheus 메트릭 스크래핑)
- **Logs**: CloudWatch Logs (python-json-logger)
- **Traces**: AWS X-Ray (OpenTelemetry SDK)
- **Errors**: CloudWatch Logs Insights

### Infrastructure
- Docker & Docker Compose
- AWS (CloudWatch, X-Ray)
- SQLite (개발용), PostgreSQL (프로덕션)

## 🔧 개발 가이드

### 로컬 개발 (Docker 없이)

```bash
# 가상환경 생성
python -m venv venv
source venv/bin/activate

# 의존성 설치
pip install -r requirements.txt

# 환경변수 설정
export SECRET_KEY=your-secret-key
export OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318

# Django 서버 실행
python manage.py runserver

# 별도 터미널에서 Celery worker 실행
celery -A observability worker -l info
```

### 새로운 Celery Task 추가

`api/tasks.py`에 새 태스크 정의:

```python
from celery import shared_task
from opentelemetry import trace

tracer = trace.get_tracer(__name__)

@shared_task
def my_new_task(param):
    with tracer.start_as_current_span("my_new_task") as span:
        span.set_attribute("param", param)
        # 작업 수행
        return result
```

### 커스텀 Span 추가

```python
from opentelemetry import trace

tracer = trace.get_tracer(__name__)

def my_function():
    with tracer.start_as_current_span("my_operation") as span:
        span.set_attribute("custom.attribute", "value")
        # 작업 수행
```

## 📝 주요 설정 파일

- `observability/settings/base.py` - OpenTelemetry, CloudWatch, Celery 설정
- `adot/config.yaml` - ADOT Collector 설정 (OTLP receivers, AWS exporters)
- `docker-compose.local.yml` - 간소화된 4-컨테이너 스택

## 🐛 트러블슈팅

### ADOT Collector가 데이터를 전송하지 않는 경우

```bash
# ADOT Collector 로그 확인
docker-compose -f docker-compose.local.yml logs -f adot-collector

# AWS 자격 증명 확인
docker-compose -f docker-compose.local.yml exec adot-collector env | grep AWS

# ADOT 메트릭 엔드포인트 확인 (self-monitoring)
curl http://localhost:8888/metrics
```

### X-Ray에 트레이스가 나타나지 않는 경우

1. OpenTelemetry 환경변수 확인:
```bash
docker-compose -f docker-compose.local.yml exec api env | grep OTEL
```

2. AWS IAM 권한 확인:
   - `xray:PutTraceSegments`
   - `xray:PutTelemetryRecords`

3. ADOT Collector 설정의 `awsxray` exporter 확인

### CloudWatch Logs에 로그가 없는 경우

1. Log Group이 자동 생성되었는지 확인:
   - `/aws/observability/django`

2. IAM 권한 확인:
   - `logs:CreateLogGroup`
   - `logs:CreateLogStream`
   - `logs:PutLogEvents`

3. Django 로그가 콘솔에 출력되는지 확인:
```bash
docker-compose -f docker-compose.local.yml logs -f api | grep api_requests
```

## 📚 참고 자료

- [AWS Distro for OpenTelemetry](https://aws-otel.github.io/)
- [OpenTelemetry Python Documentation](https://opentelemetry.io/docs/instrumentation/python/)
- [AWS X-Ray Documentation](https://docs.aws.amazon.com/xray/)
- [CloudWatch Logs Insights Query Syntax](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html)
- [ADOT Collector Configuration](https://aws-otel.github.io/docs/getting-started/collector)

## 📄 라이선스

이 프로젝트는 MIT 라이선스 하에 배포됩니다. 자세한 내용은 LICENSE 파일을 참조하세요.
