# Amazon Managed Grafana 설정 가이드

이 가이드는 ADOT Collector가 수집한 MELT 데이터를 Amazon Managed Grafana에서 통합 대시보드로 시각화하는 방법을 설명합니다.

## 📋 목차
1. [Amazon Managed Grafana 워크스페이스 생성](#1-amazon-managed-grafana-워크스페이스-생성)
2. [데이터 소스 연결](#2-데이터-소스-연결)
3. [통합 대시보드 구축](#3-통합-대시보드-구축)
4. [비용 및 무료 체험](#4-비용-및-무료-체험)

---

## 1. Amazon Managed Grafana 워크스페이스 생성

### 1.1 AWS Console 접속
```
AWS Console → Services → Amazon Managed Grafana
또는 https://console.aws.amazon.com/grafana/
```

### 1.2 워크스페이스 생성
1. **"Create workspace"** 버튼 클릭
2. 워크스페이스 이름 입력 (예: `observability-dashboard`)
3. 설명 입력 (선택 사항)

### 1.3 인증 방법 선택
두 가지 옵션 중 선택:

**옵션 A: AWS IAM Identity Center (AWS SSO) - 권장**
- 조직 내 여러 사용자 관리에 적합
- SSO 통합 인증
- 설정 단계:
  1. "Authentication" 섹션에서 **AWS IAM Identity Center** 선택
  2. SSO가 없는 경우 자동으로 생성 안내

**옵션 B: SAML**
- 기존 SAML 2.0 ID 제공자 사용
- Okta, Azure AD 등과 연동

**개발/테스트용 간단 설정**:
- AWS IAM Identity Center 선택
- 이메일로 사용자 초대 가능

### 1.4 데이터 소스 권한 설정
"Service managed" 옵션 선택 (권장):
- ✅ **Amazon CloudWatch** 체크
- ✅ **AWS X-Ray** 체크
- ✅ **AWS IoT SiteWise** (선택 사항)
- ✅ **Amazon Managed Service for Prometheus** (선택 사항)

이 설정으로 Grafana가 자동으로 필요한 IAM 권한을 받습니다.

### 1.5 추가 설정
- **Notification channels**: SNS, Slack 등 알림 채널 설정 (선택 사항)
- **Data source permissions**: 사용자별 데이터 소스 접근 제어 (선택 사항)
- **Network access**: VPC 내부 접근 설정 (프로덕션 권장)

### 1.6 생성 완료
- **"Create workspace"** 버튼 클릭
- 생성까지 **약 5-10분** 소요
- 상태가 "ACTIVE"가 되면 사용 가능

---

## 2. 데이터 소스 연결

워크스페이스가 활성화되면 데이터 소스를 연결합니다.

### 2.1 Grafana 워크스페이스 접속
1. Amazon Managed Grafana 콘솔에서 워크스페이스 선택
2. **"Grafana workspace URL"** 클릭
3. SSO 로그인 진행

### 2.2 CloudWatch 데이터 소스 추가

#### 방법 1: AWS 데이터 소스 자동 구성 (권장)
1. Grafana 좌측 메뉴 → **AWS 아이콘** (클라우드 모양)
2. **"AWS services"** → **"CloudWatch"** 선택
3. **"Add data source"** 클릭
4. 설정:
   - **Default Region**: `ap-northeast-2` (서울)
   - **Accounts**: 현재 AWS 계정 선택
   - **Auth Provider**: `Workspace IAM Role` (자동 선택)
5. **"Add 1 data source"** 클릭

#### 방법 2: 수동 추가
1. 좌측 메뉴 → **Configuration (톱니바퀴)** → **Data sources**
2. **"Add data source"** → **"CloudWatch"** 검색
3. 설정:
   - **Name**: `CloudWatch-Seoul`
   - **Default Region**: `ap-northeast-2`
   - **Auth Provider**: `Workspace IAM Role`
   - **Assume Role ARN**: (비워둠 - Service managed 사용 시)
4. **"Save & test"** 클릭
   - "Data source is working" 메시지 확인

### 2.3 X-Ray 데이터 소스 추가

#### AWS Application Signals 플러그인 사용
1. Grafana 좌측 메뉴 → **AWS 아이콘**
2. **"AWS services"** → **"X-Ray"** 선택
3. **"Add data source"** 클릭
4. 설정:
   - **Default Region**: `ap-northeast-2`
   - **Accounts**: 현재 AWS 계정 선택
   - **Auth Provider**: `Workspace IAM Role`
5. **"Add 1 data source"** 클릭

#### 수동 추가 (대안)
1. **Configuration** → **Data sources** → **Add data source**
2. **"AWS X-Ray"** 또는 **"AWS Application Signals"** 검색
3. 설정:
   - **Name**: `X-Ray-Seoul`
   - **Default Region**: `ap-northeast-2`
   - **Auth Provider**: `Workspace IAM Role`
4. **"Save & test"** 클릭

### 2.4 필요한 IAM 권한 확인

Amazon Managed Grafana의 Service-managed 권한에는 다음이 포함됩니다:

**CloudWatch 권한**:
```json
{
  "Effect": "Allow",
  "Action": [
    "cloudwatch:DescribeAlarmsForMetric",
    "cloudwatch:DescribeAlarmHistory",
    "cloudwatch:DescribeAlarms",
    "cloudwatch:ListMetrics",
    "cloudwatch:GetMetricData",
    "cloudwatch:GetInsightRuleReport"
  ],
  "Resource": "*"
}
```

**CloudWatch Logs 권한**:
```json
{
  "Effect": "Allow",
  "Action": [
    "logs:DescribeLogGroups",
    "logs:GetLogGroupFields",
    "logs:StartQuery",
    "logs:StopQuery",
    "logs:GetQueryResults",
    "logs:GetLogEvents"
  ],
  "Resource": "*"
}
```

**X-Ray 권한**:
```json
{
  "Effect": "Allow",
  "Action": [
    "xray:BatchGetTraces",
    "xray:GetTraceSummaries",
    "xray:GetTraceGraph",
    "xray:GetGroups",
    "xray:GetTimeSeriesServiceStatistics",
    "xray:GetInsightSummaries",
    "xray:GetInsight",
    "ec2:DescribeRegions"
  ],
  "Resource": "*"
}
```

---

## 3. 통합 대시보드 구축

### 3.1 대시보드 템플릿 임포트

1. Grafana 좌측 메뉴 → **Dashboards** → **Import**
2. **"Upload JSON file"** 클릭
3. 프로젝트의 `grafana/dashboards/melt-unified-dashboard.json` 파일 선택
4. 데이터 소스 매핑:
   - **CloudWatch**: 위에서 생성한 CloudWatch 데이터 소스 선택
   - **X-Ray**: 위에서 생성한 X-Ray 데이터 소스 선택
5. **"Import"** 클릭

### 3.2 대시보드 구성 요소

임포트된 대시보드는 다음 패널을 포함합니다:

#### Row 1: Service Overview
- **Total Requests** - 전체 요청 수 (24시간)
- **Average Response Time** - 평균 응답 시간
- **Error Rate** - 에러율 (%)
- **Active Connections** - 현재 활성 연결 수

#### Row 2: Metrics
- **Request Count by Status** - 상태 코드별 요청 수 (200, 400, 500)
- **Response Time Histogram** - 응답 시간 분포
- **Requests per Endpoint** - 엔드포인트별 요청 수

#### Row 3: Logs
- **Recent Errors** - 최근 에러 로그 (CloudWatch Logs Insights)
- **Slow Requests** - 느린 요청 (response_time_ms > 1000)
- **Logs by Trace ID** - trace_id 필터링 (변수 사용)

#### Row 4: Traces
- **X-Ray Service Map** - 서비스 의존성 맵
- **Trace Timeline** - 선택된 trace의 상세 타임라인
- **Trace Statistics** - 평균 duration, error count

#### Row 5: Celery & Redis
- **Celery Task Status** - 성공/실패 작업 수
- **Redis Operations** - Redis 명령어 실행 통계
- **Cache Hit Rate** - 캐시 히트율

### 3.3 변수 설정

대시보드 상단의 변수를 사용하여 필터링:
- **Environment**: `local`, `production`
- **Time Range**: 최근 15분, 1시간, 24시간, 7일
- **Trace ID**: 특정 trace 조회
- **Endpoint**: API 엔드포인트 필터링

### 3.4 알림 설정 (선택 사항)

1. 대시보드 패널 클릭 → **Edit**
2. **Alert** 탭 선택
3. 조건 설정:
   - 예: "Error rate > 5% for 5 minutes"
4. Notification channel 선택 (SNS, Slack 등)
5. **"Save"** 클릭

---

## 4. 비용 및 무료 체험

### 4.1 무료 체험
- **기간**: 90일
- **사용자**: 최대 5명
- **제한 사항**: Editor/Viewer 합산 5명까지 무료

### 4.2 가격 정책 (2024년 기준)

| 라이선스 타입 | 월 비용 | 권한 |
|--------------|---------|------|
| **Editor** | $9/사용자 | 대시보드 생성/수정, 알림 설정, 사용자 관리 |
| **Viewer** | $5/사용자 | 대시보드 조회만 가능 |
| **Enterprise Plugin** | $45/사용자 | 3rd party 엔터프라이즈 데이터 소스, 지원 |

### 4.3 비용 계산 예시

**소규모 팀 (1 Editor + 0 Viewer)**:
```
월 비용 = 1 × $9 = $9
```

**중규모 팀 (2 Editor + 5 Viewer)**:
```
월 비용 = 2 × $9 + 5 × $5 = $43
```

**대규모 팀 (10 Editor + 20 Viewer)**:
```
월 비용 = 10 × $9 + 20 × $5 = $190
```

### 4.4 비용 절감 팁
1. **최소 Editor 사용**: 대부분의 사용자를 Viewer로 설정
2. **월별 활성 사용자만 과금**: 로그인하지 않은 사용자는 무료
3. **90일 무료 체험 활용**: 프로젝트 초기에 충분히 테스트

### 4.5 추가 비용
- **데이터 전송**: CloudWatch/X-Ray 데이터 쿼리 시 AWS 데이터 전송 비용
- **CloudWatch Logs Insights**: 스캔한 데이터 GB당 $0.005
- **X-Ray**: 트레이스 기록 및 검색 비용 별도

---

## 5. 트러블슈팅

### 5.1 데이터 소스 연결 실패

**증상**: "Data source is not working" 에러

**해결 방법**:
1. IAM 권한 확인:
   - Amazon Managed Grafana 콘솔 → 워크스페이스 → "Data sources" 탭
   - CloudWatch/X-Ray에 "Service-managed" 활성화 확인
2. 리전 확인:
   - 데이터 소스 설정에서 `ap-northeast-2` 선택 확인
3. 방화벽/VPC 설정:
   - Grafana 워크스페이스가 CloudWatch/X-Ray에 접근 가능한지 확인

### 5.2 메트릭이 표시되지 않음

**증상**: 대시보드에 "No data" 표시

**해결 방법**:
1. ADOT Collector 동작 확인:
   ```bash
   docker-compose -f docker-compose.local.yml logs -f adot-collector
   ```
2. CloudWatch 메트릭 확인:
   - AWS Console → CloudWatch → Metrics → `Observability/Django` namespace 확인
3. Time range 조정:
   - 대시보드 상단 시간 범위를 "Last 24 hours"로 변경

### 5.3 X-Ray 트레이스가 없음

**증상**: X-Ray Service Map이 비어있음

**해결 방법**:
1. 트레이스 생성 확인:
   ```bash
   curl -X POST http://localhost:8000/api/trace/order \
     -H "Content-Type: application/json" \
     -d '{"order_id": "TEST-001", "user_id": "USER-123"}'
   ```
2. AWS X-Ray 콘솔에서 트레이스 확인:
   - https://console.aws.amazon.com/xray/home?region=ap-northeast-2
3. ADOT Collector X-Ray exporter 로그 확인

### 5.4 로그가 표시되지 않음

**증상**: CloudWatch Logs Insights 쿼리 결과 없음

**해결 방법**:
1. Log Group 확인:
   - AWS Console → CloudWatch → Log groups → `/aws/observability/django` 존재 확인
2. 로그 스트림 확인:
   - Log group 내 log streams 존재 여부
3. 쿼리 문법 확인:
   ```
   fields @timestamp, @message
   | sort @timestamp desc
   | limit 20
   ```

---

## 6. 다음 단계

### 6.1 커스텀 대시보드 생성
- Grafana UI에서 직접 새 대시보드 생성
- 패널 추가 및 쿼리 작성
- 변수 및 템플릿 활용

### 6.2 알림 설정
- SNS Topic 생성 및 Grafana 연동
- Slack Webhook 설정
- 알림 규칙 정의 (Error rate > 5%, Response time > 2s 등)

### 6.3 고급 기능
- **Annotation**: 배포 시점 표시
- **Dashboard Snapshot**: 대시보드 스냅샷 공유
- **Playlist**: 대시보드 자동 순환 표시 (모니터링 화면용)

---

## 7. 참고 자료

- [Amazon Managed Grafana 공식 문서](https://docs.aws.amazon.com/grafana/)
- [CloudWatch 데이터 소스 설정](https://docs.aws.amazon.com/grafana/latest/userguide/using-amazon-cloudwatch-in-AMG.html)
- [X-Ray 데이터 소스 설정](https://docs.aws.amazon.com/grafana/latest/userguide/x-ray-data-source.html)
- [Grafana Dashboard 가이드](https://grafana.com/docs/grafana/latest/dashboards/)
- [CloudWatch Logs Insights 쿼리 문법](https://docs.aws.amazon.com/AmazonCloudWatch/latest/logs/CWL_QuerySyntax.html)
