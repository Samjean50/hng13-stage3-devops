
# Stage 3: Observability & Alerts for Blue/Green Deployment

## Overview
This project extends the Stage 2 Blue/Green deployment with observability features and Slack alerts. It includes a log watcher that monitors Nginx access logs and sends alerts for failovers and high error rates.

## Architecture
- **Nginx**: Reverse proxy with custom logging
- **Blue/Green Apps**: Your application containers
- **Alert Watcher**: Python service that monitors logs and sends Slack alerts

## Prerequisites
- Docker and Docker Compose
- Slack workspace with incoming webhook configured

## Quick Start

1. **Clone the repository**
   ```bash
   git clone <your-repo>
   cd <project-directory>

2. **Configure environment**

```bash
cp .env.example .env
# Edit .env with your Slack webhook URL
```
3. **Update .env file**

```SLACK_WEBHOOK_URL=https://hooks.slack.com/services/your/webhook/url
ACTIVE_POOL=blue
ERROR_RATE_THRESHOLD=2
WINDOW_SIZE=200
ALERT_COOLDOWN_SEC=300
```
4. **Start the services**

```bash
docker compose up -d

5. **Verify setup**

```bash
docker compose ps
curl http://localhost
```

6. **Testing Alerts**
- Test Failover Alert
1. Start with blue as active pool

2. Stop the blue container:

```bash
docker compose stop blue
```
3. Generate traffic:

``bash
for i in {1..10}; do curl http://localhost; sleep 1; done
```
4. Check Slack for failover alert

## Test Error Rate Alert
1. Use a testing tool to generate errors:

```bash
# Assuming your app has an /error endpoint
for i in {1..50}; do curl http://localhost/error; sleep 0.1; done
```
2. Monitor Slack for error rate alert

Monitoring Logs
```bash
# View all logs
docker compose logs -f

# View specific service logs
docker compose logs nginx
docker compose logs alert_watcher
docker compose logs blue
docker compose logs green

# View Nginx access logs
docker compose exec nginx tail -f /var/log/nginx/access.log
Configuration Options
Environment Variable	Default	Description
SLACK_WEBHOOK_URL	-	Slack incoming webhook URL
ACTIVE_POOL	blue	Initial active pool
ERROR_RATE_THRESHOLD	2	Error rate % threshold
WINDOW_SIZE	200	Number of requests for error calculation
ALERT_COOLDOWN_SEC	300	Seconds between alerts of same type
```

File Structure

├── docker-compose.yml
├── nginx.conf.template
├── Dockerfile
├── watcher.py
├── requirements.txt
├── .env.example
├── runbook.md
└── README.md


# Troubleshooting
1. No alerts in Slack

- Verify SLACK_WEBHOOK_URL in .env

- Check alert_watcher logs

- Verify cooldown period hasn't expired

2. Logs not being parsed

- Check Nginx log format

- Verify log volume is mounted

- Check alert_watcher can access log file

3. Failover not detected

- Verify X-App-Pool header in Nginx config

- Check both blue/green services are healthy

- Monitor Nginx access logs

# Runbook
See runbook.md for detailed alert response procedures.


## Testing and Verification

### Step 6.1: Test the Setup

1. **Start the services**:
```bash
docker compose up -d
Generate traffic to test logging:

bash
for i in {1..20}; do curl http://localhost; sleep 0.5; done
Check Nginx logs:

bash
docker compose logs nginx | tail -20
```

You should see structured JSON logs with pool information.

### Step 6.2: Test Failover Alert
Stop the active pool:

```bash
docker compose stop blue
Generate traffic to trigger failover:

bash
for i in {1..10}; do curl http://localhost; sleep 1; done
Check Slack for failover alert
```

### Step 6.3: Test Error Rate Alert
Create an error endpoint in your app or use an existing one

Generate errors:

```bash
for i in {1..50}; do curl http://localhost/error-endpoint; sleep 0.1; done
```

Check Slack for error rate alert

# Final Project Structure
Your final project structure should look like this:

project/
├── docker-compose.yml
├── nginx.conf.template
├── Dockerfile
├── watcher.py
├── requirements.txt
├── .env.example
├── runbook.md
├── README.md
└── screenshots/
    ├── slack-failover-alert.png
    ├── slack-error-alert.png
    └── nginx-logs.png
This implementation provides:

✅ Custom Nginx logging with pool information

✅ Real-time log monitoring with Python

✅ Slack alerts for failovers and error rates

✅ Configurable thresholds and cooldowns

✅ Comprehensive runbook for operators

✅ Proper Docker Compose setup with shared volumes
