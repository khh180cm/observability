# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

Django-based MELT (Metrics, Errors, Logs, Traces) observability stack using **AWS ADOT Collector** for production-grade monitoring. Simplified architecture with single sidecar pattern sending telemetry to CloudWatch and X-Ray.

**Target Scale**: MAU 200K, 660K registered users (shopping service)
**Architecture**: AWS-native MELT stack with ADOT Collector (4 containers vs. original 8)

## Development Commands

### Running the Stack

```bash
# Start all services (Django + ADOT Collector + Redis + Celery)
docker-compose -f docker-compose.local.yml -p observability-local up --build

# Stop all services
docker-compose -f docker-compose.local.yml -p observability-local down

# View logs for specific service
docker-compose -f docker-compose.local.yml -p observability-local logs -f [service_name]
# service_name: api, adot-collector, redis, celery_worker

# Rebuild without cache
docker-compose -f docker-compose.local.yml -p observability-local build --no-cache
```

### Django Management

```bash
# Run Django server locally (without Docker)
python manage.py runserver

# Create migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser

# Run Celery worker locally
celery -A observability worker -l info
```

### Environment Setup

```bash
# Copy environment template
cp env.example .env

# Required environment variables:
# - SECRET_KEY (required)
# - AWS_ACCESS_KEY_ID (for local development, use IAM role in production)
# - AWS_SECRET_ACCESS_KEY (for local development)
# - AWS_REGION (defaults to ap-northeast-2)
# - OTEL_EXPORTER_OTLP_ENDPOINT (defaults to http://adot-collector:4318)
```

## Architecture

### MELT Stack Overview

**M - Metrics (CloudWatch Metrics via ADOT)**
- Django exposes metrics via `/api/metrics` using `django-prometheus` and custom Prometheus clients
- ADOT Collector scrapes Django metrics every 5 seconds
- Metrics exported to CloudWatch Metrics namespace: `Observability/Django`
- Custom metrics: REQUEST_COUNT, REQUEST_DURATION, ACTIVE_CONNECTIONS
- ADOT also forwards OpenTelemetry metrics from Django SDK

**E - Errors (CloudWatch Logs Insights)**
- No longer using Sentry - all error tracking via CloudWatch
- APILoggingMiddleware captures errors in structured JSON logs
- CloudWatch Logs Insights queries for error analysis
- Query example: `fields @timestamp, @message | filter @message like /ERROR/ | sort @timestamp desc`
- Errors automatically linked to traces via trace_id field

**L - Logs (CloudWatch Logs via ADOT)**
- APILoggingMiddleware logs all requests/responses to console in JSON format
- ADOT Collector captures console logs and forwards to CloudWatch Logs
- Log Group: `/aws/observability/django`
- Includes: request_id (UUID), trace_id, method, path, query params, headers, client IP, user agent, request/response body, response time
- No local file storage (`api_requests.log` removed)

**T - Traces (AWS X-Ray via ADOT)**
- OpenTelemetry auto-instrumentation for Django, Celery, Redis, and HTTP requests
- Traces sent to ADOT Collector via OTLP HTTP protocol (port 4318)
- ADOT Collector converts OpenTelemetry traces to X-Ray format
- TraceID propagation across API → Celery → Redis flows
- X-Ray Service Map visualizes distributed architecture

### Settings Structure

Django settings split across `observability/settings/`:
- `base.py`: All configurations including OpenTelemetry, CloudWatch, Celery, Redis, logging
- `local.py`: Development overrides (DEBUG=True, ALLOWED_HOSTS=['*'])
- `production.py`: Production settings (not currently used)

**Critical Configuration Locations**:
- OpenTelemetry instrumentation: `base.py` lines 213-275 (traces + metrics to ADOT)
- AWS CloudWatch config: `base.py` lines 272-275
- Sentry removed: Previously lines 191-215, now replaced with CloudWatch
- Celery configuration: `observability/celery.py` with OpenTelemetry instrumentation
- Celery broker/backend: Redis at `redis://redis:6379/0` (ElastiCache in production)
- ADOT Collector config: `adot/config.yaml` (receivers, processors, exporters)

### Data Flow Architecture

**Request Lifecycle (API → Celery → Redis → AWS)**:
1. HTTP request hits Django → OpenTelemetry creates root span with trace_id
2. APILoggingMiddleware logs request with trace_id to console (JSON format)
3. View function creates custom spans for business logic
4. If Celery task triggered → trace context propagated to worker
5. Celery worker creates child spans for task execution
6. Redis operations auto-instrumented by OpenTelemetry
7. Response logged with same trace_id, status, and response time
8. ADOT Collector receives:
   - Traces via OTLP HTTP (port 4318) → converts to X-Ray format → AWS X-Ray
   - Metrics via OTLP HTTP + Prometheus scraping (port 8000) → CloudWatch Metrics
   - Logs via console capture → CloudWatch Logs

**Correlation Between AWS Services**:
- X-Ray ↔ CloudWatch Logs: Logs contain trace_id for navigation from logs to traces
- X-Ray ↔ CloudWatch Metrics: Time-based correlation and service name matching
- CloudWatch Logs Insights: Query by trace_id to see all related logs
- X-Ray Service Map: Visualizes entire request path across services

### Middleware Order (Critical)

The middleware stack in `base.py` must maintain this order:
1. `PrometheusBeforeMiddleware` - Start metrics collection (for `/api/metrics` endpoint)
2. `APILoggingMiddleware` - Logs request/response with trace_id (after auth for user context)
3. `PrometheusAfterMiddleware` - Complete metrics collection

OpenTelemetry Django instrumentation automatically wraps all requests.
ADOT Collector scrapes `/api/metrics` and also receives OTLP data on port 4318.

### Test Endpoints

**Basic Observability Tests** (`api/views.py`):
- `/api/health` - Health check (200 OK)
- `/api/success` - 200 with 100-500ms delay
- `/api/bad-request` - 400 with 200-800ms delay
- `/api/server-error` - 500 with 300ms-1s delay
- `/api/random` - Random 200/400/500 responses
- `/api/slow` - 5-7 second delay
- `/api/metrics` - Prometheus metrics endpoint
- `/api/info` - Project information

**Distributed Tracing Tests** (`api/views.py`):
- `POST /api/trace/order` - Triggers order processing (API → Celery → Redis flow)
- `GET /api/trace/report` - Generates metrics report (complex async task with multiple spans)
- `POST /api/trace/cleanup` - Runs cleanup task (scheduled task pattern)
- `GET /api/trace/complex` - Multi-step operation (external API → DB → cache simulation)

**Celery Tasks** (`api/tasks.py`):
- `process_order(order_id, user_id)` - Multi-step order processing with validation, inventory check, payment, cache update
- `generate_metrics_report(metric_type)` - Aggregates metrics from multiple sources
- `cleanup_old_orders()` - Periodic cleanup task

Each task creates detailed spans with attributes and can simulate errors for testing.

## Key Configuration Files

- `adot/config.yaml`: ADOT Collector configuration
  - Receivers: OTLP (gRPC/HTTP), Prometheus scraper
  - Processors: Batch, resource detection, memory limiter
  - Exporters: AWS CloudWatch, CloudWatch Logs, X-Ray
  - Pipelines: Traces, Metrics, Logs
- `docker-compose.local.yml`: **4 services** (api, adot-collector, redis, celery_worker)
  - Removed: prometheus, grafana, loki, promtail, tempo (7 → 4 containers)
- `observability/settings/base.py`: Django + OpenTelemetry + AWS config
- `.env`: Environment variables for AWS credentials and Django secrets

## Service Access

**Local Development:**
- Django API: http://localhost:8000
- Django Metrics: http://localhost:8000/api/metrics (Prometheus format)
- ADOT Collector OTLP: http://localhost:4318 (HTTP), http://localhost:4317 (gRPC)
- ADOT Self-Monitoring: http://localhost:8888/metrics
- Redis: localhost:6379

**AWS Console (ap-northeast-2):**
- CloudWatch Logs: `/aws/observability/django` log group
- CloudWatch Metrics: `Observability/Django` namespace
- X-Ray Service Map: AWS X-Ray console
- X-Ray Traces: Filter by service name `observability-django`

## Dependencies

**Core Observability** (`requirements.txt`):
- `django-prometheus==2.3.1`: Automatic Django metrics (scraped by ADOT)
- `prometheus-client==0.19.0`: Custom metrics (Counter, Histogram, Gauge)
- `python-json-logger==2.0.7`: Structured logging for CloudWatch
- `opentelemetry-api==1.21.0`: OpenTelemetry API
- `opentelemetry-sdk==1.21.0`: OpenTelemetry SDK
- `opentelemetry-instrumentation-django==0.42b0`: Auto-instrumentation for Django
- `opentelemetry-instrumentation-celery==0.42b0`: Auto-instrumentation for Celery
- `opentelemetry-instrumentation-redis==0.42b0`: Auto-instrumentation for Redis
- `opentelemetry-exporter-otlp==1.21.0`: OTLP exporter to ADOT Collector

**Removed Dependencies**:
- ~~`sentry-sdk`~~: Replaced with CloudWatch Logs Insights

**Async Processing**:
- `celery==5.3.4`: Distributed task queue
- `redis==5.0.1`: Cache and message broker (ElastiCache in production)

## AWS IAM Permissions Required

For ADOT Collector to send data to AWS services:

**CloudWatch Metrics**:
- `cloudwatch:PutMetricData`

**CloudWatch Logs**:
- `logs:CreateLogGroup`
- `logs:CreateLogStream`
- `logs:PutLogEvents`
- `logs:DescribeLogStreams`

**X-Ray**:
- `xray:PutTraceSegments`
- `xray:PutTelemetryRecords`

**Recommended**: Use IAM Role for ECS tasks in production, not access keys.

## Unified Dashboard Options

### Option 1: AWS CloudWatch ServiceLens (Free, Built-in)
- **Access**: AWS Console → CloudWatch → ServiceLens
- **Features**:
  - Service Map (X-Ray based dependency visualization)
  - Automatic correlation of metrics, logs, and traces
  - No additional setup required
- **Best for**: Quick viewing without extra infrastructure

### Option 2: Amazon Managed Grafana (Recommended for Teams)
- **Setup**: See `docs/GRAFANA_SETUP.md` for detailed instructions
- **Features**:
  - Single dashboard for CloudWatch Metrics, Logs, and X-Ray
  - Customizable visualizations and alerts
  - Pre-built dashboard template: `grafana/dashboards/melt-unified-dashboard.json`
  - Query examples: `grafana/queries/logs-insights-queries.md`
- **Cost**: $9/month minimum (90-day free trial with 5 users)
- **Best for**: Production teams needing custom dashboards

### Dashboard Components (Managed Grafana)
The provided dashboard template includes:
1. **Service Overview Row**: Total requests, avg response time, error rate, active connections
2. **Metrics Row**: Request count by status, response time percentiles (p50/p90/p99)
3. **Logs Row**: Real-time error logs, slow requests (>1s)
4. **Traces Row**: X-Ray Service Map, trace timeline visualization
5. **Celery & Redis Row**: Task statistics, cache performance

### Data Source Configuration
When setting up Amazon Managed Grafana:
1. Enable **Service-managed permissions** for CloudWatch and X-Ray
2. Add **CloudWatch data source** (region: ap-northeast-2)
3. Add **AWS X-Ray data source** (or AWS Application Signals plugin)
4. Import dashboard JSON from `grafana/dashboards/melt-unified-dashboard.json`

### CloudWatch Logs Insights Queries
Common queries available in `grafana/queries/logs-insights-queries.md`:
- Error analysis (5xx errors, exceptions)
- Performance analysis (slow requests, percentiles)
- Trace-based search (query by trace_id)
- API endpoint statistics
- User behavior analysis

## Notes for Development

- **No local log files**: All logs sent to CloudWatch via ADOT Collector
- SECRET_KEY must be set in `.env`
- AWS credentials required for local development (use IAM role in production)
- Redis data is persisted in `redis_data` volume with AOF enabled
- Trace IDs are 32-character hex strings, visible in both logs and API responses
- ADOT Collector automatically creates CloudWatch Log Group if not exists
- Celery worker must be running to test distributed tracing endpoints
- OpenTelemetry instrumentation is initialized at Django startup in `base.py`
- ADOT Collector has debug logging enabled by default (change in `adot/config.yaml`)
- For production: Use ElastiCache instead of local Redis, ECS Task Roles for AWS auth
