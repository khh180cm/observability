# CloudWatch Logs Insights 쿼리 모음

이 문서는 Amazon Managed Grafana 또는 AWS Console에서 사용할 수 있는 CloudWatch Logs Insights 쿼리 예시를 제공합니다.

## 📋 목차
1. [기본 쿼리](#기본-쿼리)
2. [에러 분석](#에러-분석)
3. [성능 분석](#성능-분석)
4. [Trace 기반 검색](#trace-기반-검색)
5. [API 엔드포인트 분석](#api-엔드포인트-분석)
6. [사용자 행동 분석](#사용자-행동-분석)

---

## 기본 쿼리

### 최근 로그 조회
```
fields @timestamp, @message
| sort @timestamp desc
| limit 100
```

### 특정 시간 범위의 로그
```
fields @timestamp, @message, method, path, status_code
| filter @timestamp >= 1640000000000 and @timestamp <= 1640086400000
| sort @timestamp desc
| limit 100
```

### JSON 필드 추출
```
fields @timestamp, @message
| parse @message /"request_id":"(?<request_id>[^"]+)"/
| parse @message /"trace_id":"(?<trace_id>[^"]+)"/
| parse @message /"method":"(?<method>[^"]+)"/
| parse @message /"path":"(?<path>[^"]+)"/
| parse @message /"status_code":(?<status_code>\d+)/
| display @timestamp, request_id, trace_id, method, path, status_code
| limit 100
```

---

## 에러 분석

### 모든 에러 로그 조회
```
fields @timestamp, @message, trace_id, method, path, status_code
| filter @message like /ERROR/ or status_code >= 500
| sort @timestamp desc
| limit 100
```

### 5xx 에러만 필터링
```
fields @timestamp, method, path, status_code, response_time_ms, trace_id
| filter status_code >= 500 and status_code < 600
| sort @timestamp desc
| limit 50
```

### 에러율 계산 (시간대별)
```
stats count(*) as total_requests,
      sum(status_code >= 500) as error_count,
      (sum(status_code >= 500) * 100.0 / count(*)) as error_rate
by bin(@timestamp, 5m)
| sort @timestamp desc
```

### 엔드포인트별 에러 건수
```
fields path, status_code
| filter status_code >= 500
| stats count(*) as error_count by path
| sort error_count desc
| limit 20
```

### 특정 에러 메시지 검색
```
fields @timestamp, @message, trace_id, path
| filter @message like /division by zero/
| sort @timestamp desc
| limit 50
```

### Exception Stack Trace 조회
```
fields @timestamp, @message
| filter @message like /Traceback/ or @message like /Exception/
| sort @timestamp desc
| limit 20
```

---

## 성능 분석

### 느린 요청 탐지 (> 1초)
```
fields @timestamp, method, path, response_time_ms, trace_id
| filter response_time_ms > 1000
| sort response_time_ms desc
| limit 50
```

### 평균 응답 시간 (엔드포인트별)
```
stats avg(response_time_ms) as avg_response_time,
      max(response_time_ms) as max_response_time,
      min(response_time_ms) as min_response_time,
      count(*) as request_count
by path
| sort avg_response_time desc
```

### 응답 시간 백분위수 (p50, p90, p99)
```
stats pct(response_time_ms, 50) as p50,
      pct(response_time_ms, 90) as p90,
      pct(response_time_ms, 99) as p99,
      avg(response_time_ms) as avg
by bin(@timestamp, 5m)
| sort @timestamp desc
```

### 가장 느린 10개 요청
```
fields @timestamp, method, path, response_time_ms, trace_id, user_agent
| sort response_time_ms desc
| limit 10
```

### 응답 시간 분포 (히스토그램)
```
stats count(*) as request_count by floor(response_time_ms / 100) * 100 as response_time_bucket
| sort response_time_bucket asc
```

---

## Trace 기반 검색

### 특정 Trace ID로 모든 로그 조회
```
fields @timestamp, @message, method, path, status_code, response_time_ms
| filter trace_id = "your-trace-id-here"
| sort @timestamp asc
```

### Trace ID로 전체 플로우 재구성
```
fields @timestamp, @message
| filter trace_id = "your-trace-id-here"
| parse @message /"span_name":"(?<span_name>[^"]+)"/
| parse @message /"duration_ms":(?<duration_ms>\d+)/
| display @timestamp, span_name, duration_ms
| sort @timestamp asc
```

### 에러가 발생한 Trace만 조회
```
fields @timestamp, trace_id, method, path, status_code, @message
| filter status_code >= 500
| sort @timestamp desc
| limit 50
```

### 특정 시간 이상 소요된 Trace 조회
```
fields @timestamp, trace_id, method, path, response_time_ms
| filter response_time_ms > 2000
| sort response_time_ms desc
| limit 30
```

---

## API 엔드포인트 분석

### 엔드포인트별 요청 수
```
stats count(*) as request_count by path
| sort request_count desc
| limit 20
```

### HTTP 메서드별 요청 수
```
stats count(*) as request_count by method
| sort request_count desc
```

### 상태 코드별 요청 수
```
stats count(*) as request_count by status_code
| sort status_code asc
```

### 엔드포인트 + 메서드별 통계
```
stats count(*) as total_requests,
      avg(response_time_ms) as avg_response_time,
      sum(status_code >= 500) as error_count
by path, method
| sort total_requests desc
| limit 30
```

### 시간대별 요청 수 (5분 단위)
```
stats count(*) as request_count by bin(@timestamp, 5m)
| sort @timestamp desc
```

### 가장 많이 호출된 API Top 10
```
fields path, method
| stats count(*) as call_count by path, method
| sort call_count desc
| limit 10
```

### 엔드포인트별 Latency 백분위수 (p50, p90, p95, p99) 및 TPS
```
fields path, response_time_ms
| stats pct(response_time_ms, 50) as p50,
        pct(response_time_ms, 90) as p90,
        pct(response_time_ms, 95) as p95,
        pct(response_time_ms, 99) as p99,
        avg(response_time_ms) as avg_latency,
        count(*) as total_requests
  by path
| sort p99 desc
| limit 20
```

### TPS (Transactions Per Second) by Endpoint
```
fields path
| stats count(*) as request_count by path, bin(@timestamp, 1m) as time_bucket
| fields path, request_count / 60 as tps, time_bucket
| sort time_bucket desc, tps desc
```

### Top 10 가장 느린 엔드포인트 (p99 기준)
```
fields path, response_time_ms
| filter response_time_ms > 0
| stats pct(response_time_ms, 99) as p99_latency,
        pct(response_time_ms, 95) as p95_latency,
        avg(response_time_ms) as avg_latency,
        count(*) as total_requests
  by path
| sort p99_latency desc
| limit 10
```

### Top 10 가장 높은 TPS 엔드포인트
```
fields path
| stats count(*) as total_requests by path
| fields path, total_requests, total_requests / 3600 as avg_tps_per_hour
| sort avg_tps_per_hour desc
| limit 10
```

### 엔드포인트별 성능 요약 (완전 통합)
```
fields path, response_time_ms, status_code
| stats count(*) as total_requests,
        pct(response_time_ms, 50) as p50,
        pct(response_time_ms, 90) as p90,
        pct(response_time_ms, 95) as p95,
        pct(response_time_ms, 99) as p99,
        avg(response_time_ms) as avg_latency,
        max(response_time_ms) as max_latency,
        sum(status_code >= 500) as error_count,
        (sum(status_code >= 500) * 100.0 / count(*)) as error_rate
  by path
| fields path, total_requests, p50, p90, p95, p99, avg_latency, max_latency, error_count, error_rate
| sort p99 desc
| limit 20
```

---

## 사용자 행동 분석

### User Agent별 요청 수
```
stats count(*) as request_count by user_agent
| sort request_count desc
| limit 20
```

### 클라이언트 IP별 요청 수
```
stats count(*) as request_count by client_ip
| sort request_count desc
| limit 20
```

### 특정 IP의 활동 조회
```
fields @timestamp, method, path, status_code, response_time_ms
| filter client_ip = "1.2.3.4"
| sort @timestamp desc
| limit 100
```

### 모바일 vs 데스크톱 요청
```
stats count(*) as request_count by
  case
    when user_agent like /Mobile/ then "Mobile"
    when user_agent like /Android/ then "Mobile"
    when user_agent like /iPhone/ then "Mobile"
    else "Desktop"
  end as device_type
| sort request_count desc
```

### 요청 헤더 분석
```
fields @timestamp, path, user_agent, client_ip
| parse @message /"headers":\{[^\}]*"referer":"(?<referer>[^"]+)"/
| parse @message /"headers":\{[^\}]*"accept-language":"(?<language>[^"]+)"/
| display @timestamp, path, referer, language, user_agent
| limit 100
```

---

## 고급 쿼리

### 동시 요청 수 추정
```
stats count(*) as concurrent_requests by bin(@timestamp, 1s)
| sort concurrent_requests desc
| limit 20
```

### 요청 성공률 (시간대별)
```
stats count(*) as total,
      sum(status_code >= 200 and status_code < 300) as success,
      (sum(status_code >= 200 and status_code < 300) * 100.0 / count(*)) as success_rate
by bin(@timestamp, 5m)
| sort @timestamp desc
```

### Celery Task 로그 조회
```
fields @timestamp, @message
| filter @message like /celery/
| parse @message /"task":"(?<task_name>[^"]+)"/
| parse @message /"status":"(?<task_status>[^"]+)"/
| display @timestamp, task_name, task_status, @message
| sort @timestamp desc
| limit 50
```

### Redis 작업 로그
```
fields @timestamp, @message
| filter @message like /redis/
| parse @message /"command":"(?<redis_command>[^"]+)"/
| parse @message /"key":"(?<redis_key>[^"]+)"/
| display @timestamp, redis_command, redis_key
| sort @timestamp desc
| limit 50
```

### 특정 사용자의 전체 활동 추적
```
fields @timestamp, method, path, status_code, response_time_ms, trace_id
| parse @message /"user_id":"(?<user_id>[^"]+)"/
| filter user_id = "USER-123"
| sort @timestamp asc
| limit 100
```

### Request/Response Body 크기 분석
```
fields @timestamp, path, request_size, response_size
| parse @message /"request_size":(?<request_size>\d+)/
| parse @message /"response_size":(?<response_size>\d+)/
| stats avg(request_size) as avg_request_size,
        avg(response_size) as avg_response_size,
        max(request_size) as max_request_size,
        max(response_size) as max_response_size
by path
| sort avg_response_size desc
```

### 특정 기간 동안의 트래픽 패턴
```
stats count(*) as request_count by bin(@timestamp, 1h) as hour
| sort hour desc
```

---

## Grafana에서 사용하기

### Grafana 패널에 쿼리 추가

1. **Log Panel 생성**
   - Panel → Add → Logs
   - Data source: CloudWatch 선택

2. **쿼리 입력**
   - Query mode: "Logs Insights" 선택
   - Log groups: `/aws/observability/django` 선택
   - 위의 쿼리 중 하나를 입력

3. **변수 사용**
   ```
   fields @timestamp, method, path, status_code, response_time_ms
   | filter trace_id = "$trace_id"
   | sort @timestamp asc
   ```
   - Dashboard 변수 `$trace_id` 사용 가능

4. **Time Range 자동 적용**
   - Grafana의 time picker가 자동으로 `@timestamp` 필터 적용

---

## 비용 최적화 팁

### 1. Limit 사용
항상 `limit`을 사용하여 스캔되는 로그 양 제한:
```
| limit 100
```

### 2. 필요한 필드만 조회
```
# 나쁨 (모든 데이터 스캔)
fields @message

# 좋음 (필요한 필드만)
fields @timestamp, path, status_code
```

### 3. 시간 범위 좁히기
- Grafana time picker를 사용하여 필요한 시간 범위만 조회
- 기본적으로 최근 1시간 또는 6시간으로 제한

### 4. 필터 우선 적용
```
# 좋음 (먼저 필터링 후 정렬)
| filter status_code >= 500
| sort @timestamp desc
| limit 50
```

---

## 참고 자료

- [CloudWatch Logs Insights 쿼리 문법](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html)
- [지원되는 함수 목록](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax-operations-functions.html)
- [CloudWatch Logs 가격](https://aws.amazon.com/cloudwatch/pricing/)
