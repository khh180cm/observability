# Django Observability Toy Project

Django + Prometheus + Grafana를 활용한 가관측성(Observability) 토이 프로젝트

## 🏗️ 프로젝트 구조

```
observability/
├── api/                          # 가관측성 테스트용 API 앱
│   ├── views.py                  # API 엔드포인트들
│   ├── urls.py                   # API URL 라우팅
│   └── ...
├── observability/                # Django 프로젝트 설정
│   ├── settings/                 # 환경별 설정 분리
│   │   ├── __init__.py          # 설정 패키지 초기화
│   │   ├── base.py              # 기본 설정
│   │   ├── local.py             # 로컬 개발 설정
│   │   └── production.py        # 프로덕션 설정
│   └── ...                  
├── grafana/                      # Grafana 설정
│   └── provisioning/            # 자동 프로비저닝 설정
│       ├── datasources/         # 데이터 소스 설정
│       │   └── prometheus.yml   # Prometheus 데이터 소스
│       └── dashboards/          # 대시보드 설정
│           └── dashboard.yml    # 대시보드 프로비저닝
├── prometheus/                   # Prometheus 설정
│   └── config/                  # Prometheus 설정 파일들
│       └── prometheus.yml       # 메인 설정 파일
├── docker-compose.local.yml     # 로컬 개발용 Docker Compose
├── Dockerfile                   # Django 앱용 Docker 이미지
├── .dockerignore               # Docker 빌드 시 제외할 파일들
├── .gitignore                  # Git 제외 파일 목록
├── requirements.txt             # Python 의존성
├── env.example                  # 환경변수 예시 파일
├── manage.py                    # Django 관리 스크립트
└── LICENSE                      # 라이선스 파일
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

### 2. 도커 컴포즈로 실행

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