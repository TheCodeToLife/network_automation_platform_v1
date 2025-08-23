# Network Alert Webhook Service

A FastAPI-based webhook receiver that processes network alerting data from Prometheus Alertmanager and automatically manages Jira tickets only for peering link outages as a demo. The program has been modualarized to allow for further development and integration into other systems, but is not intended for production use. 

## 🎯 Purpose

This service automatically:
- **Receives** network alerts from Prometheus Alertmanager
- **Identifies** peering links using device/interface mapping
- **Creates** Jira tickets for link outages (one ticket per link, regardless of reporting endpoints)
- **Updates** tickets with status changes
- **Auto-closes** tickets after configurable resolution periods defined in .env.

Features:
- **Status Tracking**: Real-time ticket status via REST API
- **Health Monitoring**: Health check and metrics endpoints
- **Link-based Grouping**: Multiple devices reporting the same link outage share one ticket
- **Intelligent Mapping**: Uses device names and interface descriptions to identify link endpoints

## 🏗️ Architecture

```
Alertmanager → FastAPI Webhook → Link Analyzer → Ticket Manager → Jira
                    ↓
               In-Memory Store (active tickets)
```
## Components

- **FastAPI App** (`main.py`): Webhook endpoint and API
- **Link Analyzer** (`link/analyzer.py`): Extracts peering link information
- **Ticket Manager** (`ticket/manager.py`): Manages tickets and their lifecycle
- **Jira Client** (`jira_service/client.py`): Interacts with Jira API for creating and updating tickets

### AI Assistance

AI was utilized to enhance efficiency and effectiveness during the 48-hour demo period, acting as a force multiplier.

## Modularity and Scalability

### Production Requirements (10,000+ devices)

#### 1. Persistent Storage
```python
# Replace in-memory dict with database
PostgreSQL + Redis cluster
Connection pooling
```

#### 2. Horizontal Scaling
```yaml
# Multiple FastAPI instances
Load balancer (nginx/HAProxy)
Container orchestration (Kubernetes)
```

#### 3. Async Processing
```python
# Background workers for Jira operations
Message queue (Redis/RabbitMQ)
Circuit breakers for API failures
```

#### 4. Caching Layer
```python
# Fast lookups for frequent operations
Redis cache for active tickets
Database query optimization
```


## Getting Started

1. Follow the root-level README.md
2. Access Prometheus and the FastAPI application at `http://localhost:9090` and `http://localhost:8000`, respectively.

### Prerequisites

- See root-level README.md

### 1. Environment Configuration

```bash
# .env
JIRA_SERVER=https://your-company.atlassian.net
JIRA_USERNAME=your-email@company.com
JIRA_API_TOKEN=your-api-token
JIRA_PROJECT_KEY=NPA 

AUTO_CLOSE_HOURS=24
LOG_LEVEL=INFO
```

### 2. Deploy

```bash
/monitoring/docker-compose up -d
```

### 3. Configure Alertmanager

Add webhook configuration to `alertmanager.yml`:

```yaml
route:
  routes:
  - match:
      alertname: InterfaceDown
    receiver: network-webhook

receivers:
- name: network-webhook
  webhook_configs:
  - url: http://your-webhook-service:8000/webhook/alertmanager
    send_resolved: true
```

## 📡 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/webhook/alertmanager` | Receive Alertmanager webhooks |
| `GET` | `/` | Health check and service status |
| `GET` | `/tickets` | List all active tickets |
| `GET` | `/test/{device}/{interface}` | Test link ID generation |

### Example Usage

```bash
# Health check
curl http://localhost:8000/

# View active tickets
curl http://localhost:8000/tickets

# Test link mapping
curl "http://localhost:8000/test/router1/GigE0-1-0-1?description=To%20router2%20GigE0-2-0-1"
```

### Link Detection Logic

The service identifies peering links using:

1. **Interface descriptions** containing "To {device}" patterns
2. **Device naming conventions** (e.g., router1, router2)
3. **Standardized link IDs** in format: `device1-interface1--device2-interface2`

Example:
- Device: `router1`, Interface: `GigE0-1-0-1`, Description: `To router2 GigE0-2-0-1`
- Generated Link ID: `router1-GigE0-1-0-1--router2-GigE0-2-0-1`

## 📊 Monitoring

### Health Endpoint Response

```json
{
  "status": "ok",
  "active_tickets": 3,
  "auto_close_hours": 24
}
```

### Logs

```bash
# View logs
docker-compose logs -f fastapi-webhook

# Key log patterns
INFO:ticket.manager:Processing router1-GigE0-1-0-1--router2-GigE0-2-0-1: firing
INFO:jira_service.client:Created ticket NOC-123 for link router1-GigE0-1-0-1--router2-GigE0-2-0-1
```
## 🛠️ Development

### Project Structure

```
fastapi/
├── main.py                 # FastAPI application
├── config.py              # Configuration management
├── jira_service/          # Jira API client
│   ├── __init__.py
│   └── client.py
├── ticket/                # Ticket lifecycle management
│   ├── __init__.py
│   └── manager.py
├── link/                  # Link analysis logic
│   ├── __init__.py
│   └── analyzer.py
├── requirements.txt       # Python dependencies
├── docker-compose.yml     # Development deployment
├── Dockerfile            # Container definition
└── .env                  # Environment configuration
```

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Run locally
uvicorn main:app --reload --host 0.0.0.0 --port 8000

# Run tests
python -m pytest tests/
```

### Adding New Link Types

Extend `link/analyzer.py`:

```python
@staticmethod
def extract_link_info(alert: Dict[str, Any]) -> Optional[str]:
    # Add new patterns here
    if "your_pattern" in description:
        return LinkAnalyzer._generate_link_id(device1, interface1, device2, interface2)
```

## 🐛 Troubleshooting

### Common Issues

**Jira Authentication Fails**
```bash
# Check credentials
curl -u username:token https://your-jira.atlassian.net/rest/api/2/myself
```

**Webhook Not Receiving Alerts**
```bash
# Test webhook manually
curl -X POST http://localhost:8000/webhook/alertmanager \
  -H "Content-Type: application/json" \
  -d '{"alerts": [{"status": "firing", "labels": {"instance": "router1", "interface": "GigE0-1-0-1"}}]}'
```

**Link Not Detected**
```bash
# Test link ID generation
curl "http://localhost:8000/test/router1/GigE0-1-0-1?description=To%20router2%20GigE0-2-0-1"
```

### Debug Mode

```bash
# Enable debug logging
LOG_LEVEL=DEBUG docker-compose up
```
---

## Unit Tests

- See `tests/README.md`

**Questions?** Open an issue or contact (hopefully) the new guy on the network operations team :).