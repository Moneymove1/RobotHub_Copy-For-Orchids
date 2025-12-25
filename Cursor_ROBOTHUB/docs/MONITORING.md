# Monitoring & Observability

This document explains how to deploy and operate the monitoring stack for RobotTraderHub.

## Components

| Component   | Purpose                                        |
|-------------|------------------------------------------------|
| Prometheus  | Scrapes metrics from all services              |
| Grafana     | Visualizes metrics via curated dashboards      |
| Alertmanager (TODO) | Handles alert routing and notifications |


## Folder Structure

```
monitoring/
└── grafana/
    ├── dashboards/
    │   ├── system-overview.json
    │   ├── business-kpis.json
    │   └── trading-performance.json
    └── provisioning/
        └── dashboards.yml
```

## Grafana Dashboards

### 1. System Overview
File: `monitoring/grafana/dashboards/system-overview.json`

Focuses on platform health:
- Availability, latency (p95), error rate
- CPU/memory usage per service
- HTTP throughput
- Database & Redis health

### 2. Business KPIs
File: `monitoring/grafana/dashboards/business-kpis.json`

Tracks key metrics:
- Active users/subscriptions
- MRR/ARR, churn
- Conversion funnel
- Product mix & top robots

### 3. Trading Performance
File: `monitoring/grafana/dashboards/trading-performance.json`

Provides trading insights:
- Trade volume & P&L per robot
- Win rate, drawdown
- Signal conversion
- Execution latency and alerts

## Provisioning

Grafana auto-loads dashboards using `monitoring/grafana/provisioning/dashboards.yml`. Mount the directories into Grafana container:

```yaml
services:
  grafana:
    image: grafana/grafana:10.1.5
    volumes:
      - ./monitoring/grafana/dashboards:/etc/grafana/provisioning/dashboards
      - ./monitoring/grafana/provisioning:/etc/grafana/provisioning/dashboards-config
    environment:
      - GF_PATHS_PROVISIONING=/etc/grafana/provisioning
```

> Ensure a Prometheus datasource named **Prometheus** exists. Datasource provisioning can reuse existing infrastructure or be defined via `datasources.yml` if needed.

## Metrics Reference

Dashboards expect the following Prometheus metrics (already instrumented in `backend/shared/prometheus_metrics.py`):

| Metric | Description |
|--------|-------------|
| `http_requests_total` | Labeled by method, endpoint, status |
| `http_request_duration_seconds_bucket` | Histogram for HTTP latency |
| `errors_total` | Service error counts |
| `db_query_duration_seconds_*` | Database latency histogram |
| `redis_commands_total`, `redis_command_duration_seconds` | Redis usage |
| `active_users`, `active_robots` | Business gauges |
| `total_trades`, `total_signals` | Trading counters |
| `websocket_connections_active` | Real-time usage |

Custom business metrics (e.g., `mrr_usd`, `subscriptions_active_total`) should be exposed via the services responsible for billing/analytics. Placeholder panels will show empty data until those metrics exist.

## Deployment Checklist

1. Deploy Prometheus with scrape configs pointing to every service (`/metrics` endpoint).
2. Deploy Grafana with provisioning folders mounted as described above.
3. Verify datasource connection (Prometheus).
4. Open Grafana → Folder `RobotTraderHub` → Dashboards load automatically.
5. Configure RBAC/SSO for Grafana if accessing from production networks.

## Next Steps

- **Alertmanager**: Define alert rules (latency, error rate, resource saturation).
- **Logging**: Ship structured logs (`backend/shared/logging_config.py`) to ELK/Loki.
- **Tracing**: Optional integration with OpenTelemetry to trace requests across services.

For questions, reach out to the DevOps team or check `docs/DISASTER_RECOVERY.md` for operational procedures.

