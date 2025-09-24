# Django Observability Toy Project

Django + Prometheus + Grafana를 활용한 가관측성(Observability) 토이 프로젝트입니다.

## 🎯 프로젝트 목적

- **가관측성 학습**: Prometheus와 Grafana를 활용한 모니터링 시스템 구축
- **메트릭 수집**: Django 애플리케이션의 다양한 메트릭 수집 및 시각화
- **API 테스트**: 다양한 HTTP 상태 코드(200, 400, 500)를 반환하는 테스트 API 제공
- **성능 모니터링**: 응답 시간, 요청 수, 에러율 등의 메트릭 모니터링

## 🏗️ 프로젝트 구조

```
observability/
├── api/                          # 가관측성 테스트용 API 앱
│   ├── views.py                  # API 엔드포인트들
│   ├── urls.py                   # API URL 라우팅
│   └── ...
├── observability/                # Django 프로젝트 설정
│   ├── settings/                 # 환경별 설정 분리
│   │   ├── base.py              # 기본 설정
│   │   ├── local.py             # 로컬 개발 설정
│   │   └── production.py        # 프로덕션 설정
│   └── urls.py                  # 메인 URL 설정
├── grafana/                      # Grafana 설정
│   └── provisioning/            # 자동 프로비저닝 설정
├── prometheus/                   # Prometheus 설정
│   └── config/                  # Prometheus 설정 파일들
│       └── prometheus.yml       # 메인 설정 파일
├── docker-compose.local.yml     # 로컬 개발용 Docker Compose
├── Dockerfile                   # Django 앱용 Docker 이미지
├── .dockerignore               # Docker 빌드 시 제외할 파일들
├── requirements.txt             # Python 의존성
└── env.example                  # 환경변수 예시 파일
```

## 🚀 빠른 시작

### 1. 환경 설정

```bash
# 저장소 클론
git clone <repository-url>
cd observability

# 환경변수 파일 생성
cp env.example .env

# .env 파일에서 SECRET_KEY 설정 (필수!)
# SECRET_KEY=your-secret-key
```

### 2. Docker로 실행

```bash
# 모든 서비스 실행 (Django + Prometheus + Grafana)
docker-compose -f docker-compose.local.yml -p observability-local up --build
```

### 3. 서비스 접속

- **Django API**: http://localhost:8000
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)

## 📊 API 엔드포인트

### 기본 정보
- **GET** `/api/info` - 프로젝트 정보 및 사용 가능한 엔드포인트 목록

### 헬스체크
- **GET** `/api/health` - AWS 헬스체크용 간단한 헬스체크 API

### 테스트 엔드포인트
- **GET** `/api/success` - 200 OK 응답
- **GET** `/api/bad-request` - 400 Bad Request 응답
- **GET** `/api/server-error` - 500 Internal Server Error 응답
- **GET** `/api/random` - 랜덤하게 200/400/500 응답
- **GET** `/api/slow` - 느린 응답 (1-3초 지연)

### 메트릭
- **GET** `/api/metrics` - Prometheus 메트릭 엔드포인트

## 🔧 요구사항

### 시스템 요구사항
- Docker & Docker Compose
- Git


## 📈 모니터링 및 메트릭

### 수집되는 메트릭
- `django_requests_total`: 총 요청 수 (메서드, 엔드포인트, 상태별)
- `django_request_duration_seconds`: 요청 응답 시간
- `django_active_connections`: 활성 연결 수

### Grafana 대시보드
Grafana에서 다음과 같은 대시보드를 구성할 수 있습니다:
- 요청 수 및 응답 시간 그래프
- 에러율 모니터링
- 엔드포인트별 성능 분석

## 🛠️ 개발 및 디버깅

### 로그 확인
```bash
# Django 앱 로그 확인
docker-compose -f docker-compose.local.yml logs api

# Prometheus 로그 확인
docker-compose -f docker-compose.local.yml logs prometheus

# Grafana 로그 확인
docker-compose -f docker-compose.local.yml logs grafana
```

### 데이터베이스 마이그레이션
```bash
# 마이그레이션 실행
docker-compose -f docker-compose.local.yml run api python manage.py migrate

# 슈퍼유저 생성
docker-compose -f docker-compose.local.yml run api python manage.py createsuperuser
```

### Django 관리자 접속
- URL: http://localhost:8000/admin
- 위에서 생성한 슈퍼유저 계정으로 로그인

## 🧪 테스트

### API 테스트 예시
```bash
# 성공 응답 테스트
curl http://localhost:8000/api/success

# 에러 응답 테스트
curl http://localhost:8000/api/bad-request
curl http://localhost:8000/api/server-error

# 헬스체크 테스트
curl http://localhost:8000/api/health

# 메트릭 확인
curl http://localhost:8000/api/metrics
```

### 부하 테스트 (선택사항)
```bash
# Apache Bench를 사용한 간단한 부하 테스트
ab -n 100 -c 10 http://localhost:8000/api/random

```
## 📄 라이선스

이 프로젝트는 MIT 라이선스 하에 배포됩니다. 자세한 내용은 `LICENSE` 파일을 참조하세요.

## 📞 문의

프로젝트에 대한 질문이나 제안사항이 있으시면 이슈를 생성해 주세요.
