# Blue/Green Deployment Alert Runbook

## Alert Types and Meanings

### 1. Failover Alert
**Message**: "Failover Detected - Traffic switched from [old-pool] to [new-pool]"

**What it means**:
- The active traffic pool has changed from blue to green or vice versa
- This typically occurs when the primary pool becomes unhealthy
- Nginx has automatically redirected traffic to the backup pool

**Immediate Actions**:
1. Check the health of the previous active pool
   ```bash
   docker compose logs [old-pool]
   docker compose ps [old-pool]
   ```
2. Verify new pool is handling traffic correctly

```bash
curl http://localhost/health
```
3. Check Nginx logs for errors

```bash
docker compose logs nginx
```

4. Investigate why failover occurred:

- Application crashes in primary pool

- High latency/timeouts

- Resource constraints

Recovery Steps:

- Fix issues in the primary pool

- Manually switch back when stable

- Monitor metrics during recovery

2. High Error Rate Alert
Message: "High Error Rate Alert - Current error rate: X%"

What it means:

More than 2% of requests in the last 200 requests returned 5xx errors

This indicates potential upstream service issues

Could affect user experience

Immediate Actions:

1. Check application logs for both pools

```bash
docker compose logs blue
docker compose logs green
```
2. Monitor current error rate

```bash
docker compose logs alert_watcher
```
3. Check system resources

```bash
docker stats
```
4. Investigate recent deployments or changes

Mitigation Steps:

- If primary pool has high errors, consider manual failover

- Scale up resources if needed

- Roll back recent changes if applicable

- Implement circuit breaker patterns

#### Alert Suppression During Maintenance
For planned maintenance/toggles:

- Set maintenance mode flag (if implemented)

- Increase cooldown period temporarily

- Notify team about planned alerts

Temporary suppression:

```bash
# Increase cooldown to 1 hour
ALERT_COOLDOWN_SEC=3600 docker compose up -d
```

### Monitoring and Verification
#### Health Checks
```bash
# Check all services are running
docker compose ps
# Verify Nginx configuration
```docker compose exec nginx nginx -t

# Monitor logs in real-time
docker compose logs -f

# Check specific service health
curl http://localhost/health
```

#### Testing Alerts
1. Test Failover Alert:

```bash
# Stop the active pool
docker compose stop blue
```
2. Test Error Rate Alert:

```bash
# Use a tool to generate errors
for i in {1..50}; do curl http://localhost/error-endpoint; done
```

#### Escalation Procedures
1. Primary On-call (First 15 minutes)
- Acknowledge alert within 5 minutes

- Begin investigation using runbook

- Attempt initial remediation

2. Secondary Escalation (15-30 minutes)
- Engage additional team members

- Consider rollback procedures

- Update stakeholders

3. Critical Escalation (30+ minutes)
- Full team engagement

- Executive notification

- Consider emergency procedures

