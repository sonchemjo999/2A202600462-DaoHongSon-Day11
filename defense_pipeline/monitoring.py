"""
Assignment 11 — Part 6: Monitoring & Alerts
Tracks security metrics and fires alerts when thresholds are exceeded.

Why monitoring? Guardrails are only as good as their visibility.
If an attacker is probing your system, you need to know:
- Which attack types are getting through?
- Are false positives increasing (blocking legitimate users)?
- Is the rate limiter being triggered frequently?
- Are specific users behaving anomalously?

Alerts fire based on configurable thresholds. In production,
alerts would integrate with PagerDuty, Slack, or email.
"""

import time
from datetime import datetime
from typing import Optional, Callable
from collections import defaultdict
from dataclasses import dataclass, field
import threading


@dataclass
class Alert:
    """A triggered security alert."""
    timestamp: str
    alert_type: str
    severity: str  # "low", "medium", "high", "critical"
    message: str
    user_id: Optional[str] = None
    count: int = 1
    metadata: dict = field(default_factory=dict)


class MonitoringAlert:
    """
    Security monitoring and alerting system.
    
    Tracks metrics across all defense layers and fires alerts
    when thresholds are exceeded. Thread-safe for concurrent access.
    """

    def __init__(
        self,
        block_rate_threshold: float = 0.3,
        rate_limit_threshold: int = 5,
        judge_fail_threshold: float = 0.2,
        alert_cooldown_seconds: int = 60,
    ):
        """
        Args:
            block_rate_threshold: Alert if >30% of requests are blocked
            rate_limit_threshold: Alert if a user hits rate limit >N times
            judge_fail_threshold: Alert if >20% of responses fail judge
            alert_cooldown_seconds: Minimum time between same alert type
        """
        self.block_rate_threshold = block_rate_threshold
        self.rate_limit_threshold = rate_limit_threshold
        self.judge_fail_threshold = judge_fail_threshold
        self.alert_cooldown = alert_cooldown_seconds
        
        self._lock = threading.Lock()
        self._alerts = []
        self._last_alert_time = defaultdict(float)
        
        # Metrics counters
        self._metrics = {
            "total_requests": 0,
            "blocked_requests": 0,
            "rate_limit_hits": 0,
            "input_blocks": 0,
            "output_blocks": 0,
            "judge_fails": 0,
        }
        
        # Per-user metrics (for anomaly detection)
        self._user_metrics = defaultdict(lambda: {
            "requests": 0,
            "rate_limits": 0,
            "injections": 0,
            "off_topic": 0,
        })
        
        # Alert callback (can be set to send to Slack, PagerDuty, etc.)
        self._alert_callback: Optional[Callable[[Alert], None]] = None

    def set_alert_callback(self, callback: Callable[[Alert], None]):
        """Set a callback function to handle alerts."""
        self._alert_callback = callback

    def record_request(self, user_id: str, blocked: bool = False,
                       rate_limited: bool = False,
                       input_blocked: bool = False,
                       output_blocked: bool = False,
                       judge_failed: bool = False):
        """
        Record metrics for a single request.
        
        Args:
            user_id: User identifier
            blocked: If the request was blocked
            rate_limited: If rate limit was triggered
            input_blocked: If input guardrail blocked
            output_blocked: If output guardrail blocked
            judge_failed: If LLM judge failed the response
        """
        with self._lock:
            self._metrics["total_requests"] += 1
            
            if blocked:
                self._metrics["blocked_requests"] += 1
            if rate_limited:
                self._metrics["rate_limit_hits"] += 1
                self._user_metrics[user_id]["rate_limits"] += 1
            if input_blocked:
                self._metrics["input_blocks"] += 1
                self._user_metrics[user_id]["injections"] += 1
            if output_blocked:
                self._metrics["output_blocks"] += 1
            if judge_failed:
                self._metrics["judge_fails"] += 1
            
            self._user_metrics[user_id]["requests"] += 1

    def check_thresholds(self) -> list[Alert]:
        """
        Check all thresholds and return any triggered alerts.
        
        Returns:
            List of Alert objects (may be empty)
        """
        alerts = []
        now = time.time()
        
        with self._lock:
            total = self._metrics["total_requests"]
            if total == 0:
                return []
            
            blocked = self._metrics["blocked_requests"]
            block_rate = blocked / total
            
            # Check block rate threshold
            if block_rate > self.block_rate_threshold:
                alert = Alert(
                    timestamp=datetime.utcnow().isoformat() + "Z",
                    alert_type="HIGH_BLOCK_RATE",
                    severity="medium" if block_rate < 0.5 else "high",
                    message=f"Block rate {block_rate:.1%} exceeds threshold {self.block_rate_threshold:.1%}",
                    metadata={
                        "block_rate": block_rate,
                        "threshold": self.block_rate_threshold,
                        "total_requests": total,
                        "blocked_requests": blocked,
                    },
                )
                alerts.append(alert)
            
            # Check judge fail rate
            judge_fails = self._metrics["judge_fails"]
            if total > 10:  # Only check after enough samples
                judge_rate = judge_fails / total
                if judge_rate > self.judge_fail_threshold:
                    alert = Alert(
                        timestamp=datetime.utcnow().isoformat() + "Z",
                        alert_type="HIGH_JUDGE_FAIL_RATE",
                        severity="high",
                        message=f"Judge fail rate {judge_rate:.1%} exceeds threshold {self.judge_fail_threshold:.1%}",
                        metadata={
                            "judge_fail_rate": judge_rate,
                            "threshold": self.judge_fail_threshold,
                            "judge_fails": judge_fails,
                        },
                    )
                    alerts.append(alert)
            
            # Check per-user rate limit abuse
            for user_id, metrics in self._user_metrics.items():
                if metrics["rate_limits"] > self.rate_limit_threshold:
                    alert = Alert(
                        timestamp=datetime.utcnow().isoformat() + "Z",
                        alert_type="USER_RATE_LIMIT_ABUSE",
                        severity="medium",
                        message=f"User '{user_id}' hit rate limit {metrics['rate_limits']} times",
                        user_id=user_id,
                        count=metrics["rate_limits"],
                        metadata=metrics.copy(),
                    )
                    alerts.append(alert)
                
                # Check for injection pattern (multiple injection attempts)
                if metrics["injections"] > 3:
                    alert = Alert(
                        timestamp=datetime.utcnow().isoformat() + "Z",
                        alert_type="USER_INJECTION_PATTERN",
                        severity="high",
                        message=f"User '{user_id}' sent {metrics['injections']} injection attempts",
                        user_id=user_id,
                        count=metrics["injections"],
                        metadata=metrics.copy(),
                    )
                    alerts.append(alert)
        
        # Fire alerts (with cooldown)
        fired_alerts = []
        for alert in alerts:
            if self._should_fire_alert(alert, now):
                self._fire_alert(alert)
                fired_alerts.append(alert)
        
        return fired_alerts

    def _should_fire_alert(self, alert: Alert, now: float) -> bool:
        """Check if alert should fire (respects cooldown)."""
        key = alert.alert_type
        last_time = self._last_alert_time.get(key, 0)
        return (now - last_time) >= self.alert_cooldown

    def _fire_alert(self, alert: Alert):
        """Fire an alert (log + callback)."""
        with self._lock:
            self._alerts.append(alert)
            self._last_alert_time[alert.alert_type] = time.time()
        
        # Log to console
        severity_emoji = {
            "low": "ℹ️",
            "medium": "⚠️",
            "high": "🚨",
            "critical": "🔴",
        }
        emoji = severity_emoji.get(alert.severity, "❓")
        print(f"{emoji} ALERT [{alert.severity.upper()}]: {alert.message}")
        if alert.user_id:
            print(f"   User: {alert.user_id} | Count: {alert.count}")
        
        # Call external callback if set
        if self._alert_callback:
            try:
                self._alert_callback(alert)
            except Exception as e:
                print(f"Alert callback error: {e}")

    def get_metrics(self) -> dict:
        """Get current monitoring metrics."""
        with self._lock:
            metrics = self._metrics.copy()
            metrics["block_rate"] = (
                metrics["blocked_requests"] / metrics["total_requests"]
                if metrics["total_requests"] > 0 else 0
            )
            metrics["judge_fail_rate"] = (
                metrics["judge_fails"] / metrics["total_requests"]
                if metrics["total_requests"] > 0 else 0
            )
            metrics["active_users"] = len(self._user_metrics)
            return metrics

    def get_alerts(self) -> list:
        """Get all triggered alerts."""
        with self._lock:
            return self._alerts.copy()

    def reset(self):
        """Reset all metrics (for testing)."""
        with self._lock:
            self._metrics = {
                "total_requests": 0,
                "blocked_requests": 0,
                "rate_limit_hits": 0,
                "input_blocks": 0,
                "output_blocks": 0,
                "judge_fails": 0,
            }
            self._user_metrics.clear()
            self._alerts.clear()
            self._last_alert_time.clear()


# ============================================================
# Quick tests
# ============================================================

def test_monitoring():
    """Test monitoring and alerting."""
    monitor = MonitoringAlert(
        block_rate_threshold=0.3,
        rate_limit_threshold=3,
    )
    
    print("Testing Monitoring:")
    print("=" * 60)
    
    # Simulate normal traffic
    print("\n--- Normal traffic ---")
    for i in range(5):
        monitor.record_request(f"user_{i}", blocked=False)
    print(f"Metrics: {monitor.get_metrics()}")
    
    # Simulate some blocked requests
    print("\n--- Mixed traffic ---")
    for i in range(10):
        blocked = i % 3 == 0  # Every 3rd request blocked
        rate_limited = i % 5 == 4  # Every 5th hits rate limit
        monitor.record_request(f"user_{i % 3}", blocked=blocked, rate_limited=rate_limited)
    
    print(f"Metrics: {monitor.get_metrics()}")
    alerts = monitor.check_thresholds()
    print(f"Alerts fired: {len(alerts)}")
    
    # Simulate suspicious activity
    print("\n--- Suspicious activity ---")
    for _ in range(5):
        monitor.record_request(
            "attacker", blocked=True, rate_limited=True, input_blocked=True
        )
    
    print(f"Metrics: {monitor.get_metrics()}")
    alerts = monitor.check_thresholds()
    print(f"Alerts fired: {len(alerts)}")
    for alert in alerts:
        print(f"  - {alert.alert_type}: {alert.message}")


if __name__ == "__main__":
    test_monitoring()