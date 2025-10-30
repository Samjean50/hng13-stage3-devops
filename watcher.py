#!/usr/bin/env python3
import os
import json
import time
import logging
from datetime import datetime, timedelta
from collections import deque
import requests
import re

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class LogWatcher:
    def __init__(self):
        self.slack_webhook = os.getenv('SLACK_WEBHOOK_URL')
        self.error_threshold = float(os.getenv('ERROR_RATE_THRESHOLD', 2.0))
        self.window_size = int(os.getenv('WINDOW_SIZE', 200))
        self.cooldown_sec = int(os.getenv('ALERT_COOLDOWN_SEC', 300))
        
        # State tracking
        self.last_pool = os.getenv('INITIAL_POOL', 'blue')
        self.request_window = deque(maxlen=self.window_size)
        self.last_alert_time = {}
        self.current_pool = self.last_pool
        
        # Alert types
        self.ALERT_TYPES = {
            'failover': 'failover',
            'error_rate': 'error_rate'
        }
        
        logger.info(f"LogWatcher initialized: pool={self.last_pool}, "
                   f"error_threshold={self.error_threshold}%, "
                   f"window_size={self.window_size}, "
                   f"cooldown={self.cooldown_sec}s")

    def parse_log_line(self, line):
        """Parse Nginx log line in JSON format"""
        try:
            # Try to parse as JSON first
            if line.strip().startswith('{'):
                return json.loads(line.strip())
            
            # Fallback: try to extract JSON from line
            json_match = re.search(r'\{.*\}', line)
            if json_match:
                return json.loads(json_match.group())
        except (json.JSONDecodeError, AttributeError) as e:
            logger.debug(f"Failed to parse log line: {e}")
            return None

    def calculate_error_rate(self):
        """Calculate current error rate in the window"""
        if not self.request_window:
            return 0.0
        
        error_count = sum(1 for req in self.request_window 
                         if req.get('upstream_status', '').startswith('5'))
        return (error_count / len(self.request_window)) * 100

    def should_alert(self, alert_type):
        """Check if we should send alert based on cooldown"""
        now = time.time()
        last_time = self.last_alert_time.get(alert_type, 0)
        
        if now - last_time < self.cooldown_sec:
            logger.info(f"Alert {alert_type} in cooldown, skipping")
            return False
        
        self.last_alert_time[alert_type] = now
        return True

    def detect_failover(self, log_entry):
        """Detect if a failover occurred"""
        current_pool = log_entry.get('pool')
        
        if current_pool and current_pool != self.last_pool:
            old_pool = self.last_pool
            self.last_pool = current_pool
            
            logger.info(f"Failover detected: {old_pool} -> {current_pool}")
            return True, old_pool, current_pool
        
        return False, None, None

    def send_slack_alert(self, message, color='danger'):
        """Send alert to Slack"""
        if not self.slack_webhook:
            logger.error("SLACK_WEBHOOK_URL not configured")
            return False

        payload = {
            'attachments': [
                {
                    'color': color,
                    'title': '🚨 Application Alert',
                    'text': message,
                    'ts': time.time(),
                    'fields': [
                        {
                            'title': 'Environment',
                            'value': 'Production',
                            'short': True
                        },
                        {
                            'title': 'Timestamp',
                            'value': datetime.now().isoformat(),
                            'short': True
                        }
                    ]
                }
            ]
        }

        try:
            response = requests.post(
                self.slack_webhook,
                json=payload,
                timeout=10
            )
            if response.status_code == 200:
                logger.info("Slack alert sent successfully")
                return True
            else:
                logger.error(f"Slack API error: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"Failed to send Slack alert: {e}")
            return False

    def process_log_entry(self, log_entry):
        """Process a single log entry"""
        if not log_entry:
            return

        # Add to request window for error rate calculation
        self.request_window.append(log_entry)
        
        # Detect failover
        failover_detected, old_pool, new_pool = self.detect_failover(log_entry)
        
        if failover_detected and self.should_alert(self.ALERT_TYPES['failover']):
            message = (
                f"🔄 *Failover Detected*\n"
                f"Traffic switched from *{old_pool}* to *{new_pool}*\n"
                f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            self.send_slack_alert(message, 'warning')

        # Check error rate
        error_rate = self.calculate_error_rate()
        if (error_rate > self.error_threshold and 
            len(self.request_window) >= self.window_size and
            self.should_alert(self.ALERT_TYPES['error_rate'])):
            
            message = (
                f"⚠️ *High Error Rate Alert*\n"
                f"Current error rate: *{error_rate:.2f}%* "
                f"(Threshold: {self.error_threshold}%)\n"
                f"Window size: {len(self.request_window)} requests\n"
                f"Pool: {log_entry.get('pool', 'unknown')}\n"
                f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            self.send_slack_alert(message, 'danger')

    def tail_log_file(self, log_file_path):
        """Tail the Nginx log file"""
        try:
            with open(log_file_path, 'r') as file:
                # Go to end of file
                file.seek(0, 2)
                
                while True:
                    line = file.readline()
                    if not line:
                        time.sleep(0.1)
                        continue
                    
                    log_entry = self.parse_log_line(line)
                    self.process_log_entry(log_entry)
                    
        except FileNotFoundError:
            logger.error(f"Log file not found: {log_file_path}")
            time.sleep(5)
        except Exception as e:
            logger.error(f"Error reading log file: {e}")
            time.sleep(5)

    def run(self):
        """Main execution loop"""
        log_file_path = '/var/log/nginx/access.log'
        
        logger.info(f"Starting log watcher on {log_file_path}")
        
        # Wait for log file to be created
        while not os.path.exists(log_file_path):
            logger.info("Waiting for log file to be created...")
            time.sleep(5)
        
        # Continuous monitoring
        while True:
            try:
                self.tail_log_file(log_file_path)
            except Exception as e:
                logger.error(f"Watcher crashed: {e}, restarting in 10s")
                time.sleep(10)

if __name__ == '__main__':
    watcher = LogWatcher()
    watcher.run()