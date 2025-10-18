# AWS ADOT Collector 마이그레이션 요약

## 변경 사항 개요

기존의 복잡한 8-컨테이너 MELT 스택을 AWS ADOT Collector 기반의 4-컨테이너 아키텍처로 간소화했습니다.

### 이전 아키텍처 (8 컨테이너)
```
┌─────────────────────────────────────────────────────────────┐
│  Django API  │  Prometheus  │  Grafana  │  Loki  │  Promtail │
│   Tempo      │  Redis       │  Celery Worker                  │
└─────────────────────────────────────────────────────────────┘
```

### 새로운 아키텍처 (4 컨테이너)
```
┌──────────────────────────────────────────────┐
│  Django API  │  ADOT Collector  │  Redis    │
│  Celery Worker                               │
└──────────────────────────────────────────────┘
                    ↓
         ┌──────────────────────┐
         │   AWS Services       │
         │  - CloudWatch Logs   │
         │  - CloudWatch Metrics│
         │  - X-Ray             │
         └──────────────────────┘
```

## 제거된 컴포넌트 (4개)

1. ❌ **Prometheus** → CloudWatch Metrics로 대체
2. ❌ **Grafana** → AWS Console (CloudWatch, X-Ray)로 대체
3. ❌ **Loki** → CloudWatch Logs로 대체
4. ❌ **Promtail** → ADOT Collector로 대체
5. ❌ **Tempo** → AWS X-Ray로 대체
6. ❌ **Sentry** → CloudWatch Logs Insights로 대체

## 새로운 구성요소

### ADOT Collector (단일 사이드카)
- **역할**: MELT 데이터 수집 및 AWS로 전송
- **Receivers**:
  - OTLP gRPC (port 4317)
  - OTLP HTTP (port 4318)
  - Prometheus scraper (Django `/api/metrics`)
- **Exporters**:
  - AWS CloudWatch Metrics
  - AWS CloudWatch Logs
  - AWS X-Ray

## 주요 변경 파일

### 1. 신규 생성
- ✅ `adot/config.yaml` - ADOT Collector 설정

### 2. 수정됨
- ✅ `docker-compose.local.yml` - 8개 → 4개 서비스로 축소
- ✅ `observability/settings/base.py` - Sentry 제거, CloudWatch 설정 추가
- ✅ `requirements.txt` - `sentry-sdk` 제거

### 3. 문서 업데이트
- ✅ `README.md` - AWS 아키텍처 반영
- ✅ `CLAUDE.md` - ADOT 기반 구조 설명

## 환경 변수 변경

### 이전
```bash
SECRET_KEY=...
SENTRY_DSN=...  # Optional
OTEL_EXPORTER_OTLP_ENDPOINT=http://tempo:4318
```

### 현재
```bash
SECRET_KEY=...
AWS_ACCESS_KEY_ID=...  # 로컬 개발용
AWS_SECRET_ACCESS_KEY=...  # 로컬 개발용
AWS_REGION=ap-northeast-2
OTEL_EXPORTER_OTLP_ENDPOINT=http://adot-collector:4318
```

## 데이터 플로우 비교

### 이전 (복잡)
```
Django → Tempo (Traces)
      → Loki (Logs via Promtail)
      → Prometheus (Metrics via scraping)
      → Sentry (Errors)

Grafana ← Tempo + Loki + Prometheus (통합 시각화)
```

### 현재 (간소화)
```
Django → ADOT Collector → CloudWatch Metrics
                        → CloudWatch Logs
                        → X-Ray

AWS Console ← CloudWatch + X-Ray (통합 시각화)
```

## 로그 수집 방식 변경

### 이전
```
Django → api_requests.log (파일) → Promtail → Loki
```

### 현재
```
Django → Console (JSON) → ADOT Collector → CloudWatch Logs
```
- ✅ 로컬 파일 저장 없음
- ✅ 디스크 공간 절약
- ✅ 컨테이너 재시작 시 로그 유실 방지

## 에러 추적 방식 변경

### 이전
```python
# Sentry SDK 사용
sentry_sdk.init(
    dsn=SENTRY_DSN,
    integrations=[DjangoIntegration(), ...]
)
```

### 현재
```bash
# CloudWatch Logs Insights 쿼리
fields @timestamp, @message, trace_id, status_code
| filter @message like /ERROR/ or status_code >= 500
| sort @timestamp desc
```

## AWS IAM 권한 요구사항

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "cloudwatch:PutMetricData",
        "logs:CreateLogGroup",
        "logs:CreateLogStream",
        "logs:PutLogEvents",
        "logs:DescribeLogStreams",
        "xray:PutTraceSegments",
        "xray:PutTelemetryRecords"
      ],
      "Resource": "*"
    }
  ]
}
```

## 시작 방법

```bash
# 1. 환경 변수 설정
cp env.example .env
# .env 파일에서 AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY 설정

# 2. 도커 컴포즈 실행
docker-compose -f docker-compose.local.yml -p observability-local up --build

# 3. AWS Console에서 확인
# - CloudWatch Logs: /aws/observability/django
# - CloudWatch Metrics: Observability/Django
# - X-Ray Service Map
```

## 테스트 방법

```bash
# API 호출
curl -X POST http://localhost:8000/api/trace/order \
  -H "Content-Type: application/json" \
  -d '{"order_id": "TEST-001", "user_id": "USER-123"}'

# 응답에서 trace_id 확인
# AWS X-Ray 콘솔에서 해당 trace_id로 검색
# CloudWatch Logs Insights에서 trace_id로 로그 검색
```

## 비용 절감 효과

### 인프라 비용
- **이전**: 8 컨테이너 (높은 메모리/CPU 사용)
- **현재**: 4 컨테이너 (50% 리소스 절감)

### 로컬 스토리지
- **이전**: prometheus_data, grafana_data, loki_data, tempo_data 볼륨 필요
- **현재**: redis_data만 필요 (75% 스토리지 절감)

### 관리 복잡도
- **이전**: 6개 오픈소스 도구 관리
- **현재**: ADOT Collector 1개 + AWS 관리형 서비스

## 프로덕션 배포 고려사항

1. **IAM Role 사용**: 환경변수 대신 ECS Task Role 또는 EC2 Instance Profile 사용
2. **ElastiCache**: 로컬 Redis를 AWS ElastiCache로 교체
3. **RDS**: SQLite를 RDS PostgreSQL로 교체
4. **ECS/EKS**: 컨테이너 오케스트레이션 플랫폼 사용
5. **VPC Endpoint**: CloudWatch/X-Ray VPC 엔드포인트로 트래픽 비용 절감
6. **로그 보존 정책**: CloudWatch Logs 보존 기간 설정 (비용 관리)

## 향후 확장 가능성

ADOT Collector는 OpenTelemetry 표준이므로:
- ✅ Grafana Cloud로 마이그레이션 가능
- ✅ Datadog, New Relic 등 다른 백엔드로 전환 가능
- ✅ 멀티 백엔드 동시 전송 가능 (CloudWatch + Grafana Cloud)
- ✅ 커스텀 프로세서/익스포터 추가 가능

## 문제 해결

### ADOT Collector 로그 확인
```bash
docker-compose -f docker-compose.local.yml logs -f adot-collector
```

### AWS 자격 증명 확인
```bash
docker-compose -f docker-compose.local.yml exec adot-collector env | grep AWS
```

### Django OpenTelemetry 설정 확인
```bash
docker-compose -f docker-compose.local.yml exec api env | grep OTEL
```

## 참고 자료

- [AWS ADOT Collector 문서](https://aws-otel.github.io/)
- [CloudWatch Logs Insights 쿼리 문법](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html)
- [X-Ray Service Map](https://docs.aws.amazon.com/xray/latest/devguide/xray-console.html#xray-console-servicemap)
