"""
Assignment 11 — Part 1: Rate Limiter
Sliding window rate limiting per user to prevent abuse.

Why rate limiting? It prevents brute-force attacks and API abuse.
Without it, an attacker could flood the system with thousands of
requests per minute, bypassing other guardrails through sheer volume.
This layer operates BEFORE any content inspection — it's the first gate.
"""

from collections import defaultdict, deque
import time
import threading


class RateLimiter:
    """Sliding window rate limiter per user.
    
    Uses a deque per user_id to track request timestamps within
    the sliding window. When the window fills up, calculates
    the exact wait time needed before the oldest request
    expires from the window.
    
    Thread-safe for concurrent access.
    """

    def __init__(self, max_requests: int = 10, window_seconds: int = 60):
        """
        Args:
            max_requests: Maximum requests allowed in the time window
            window_seconds: Size of the sliding window in seconds
        """
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.user_windows = defaultdict(deque)
        self._lock = threading.Lock()

    def check(self, user_id: str = "default") -> tuple[bool, float]:
        """
        Check if a request should be allowed or blocked.
        
        Args:
            user_id: Unique identifier for the user making the request
            
        Returns:
            Tuple of (allowed: bool, wait_time: float)
            - allowed: True if request can proceed, False if rate limited
            - wait_time: Seconds to wait before retrying (0 if allowed)
        """
        now = time.time()
        
        with self._lock:
            window = self.user_windows[user_id]
            
            # Remove expired timestamps from the sliding window
            # This keeps only requests within the last `window_seconds` seconds
            while window and now - window[0] >= self.window_seconds:
                window.popleft()
            
            # Check if we've exceeded the rate limit
            if len(window) >= self.max_requests:
                # Calculate how long until the oldest request expires
                oldest = window[0]
                wait_time = self.window_seconds - (now - oldest)
                return False, max(0.0, wait_time)
            
            # Allow the request: add current timestamp to the window
            window.append(now)
            return True, 0.0

    def reset_user(self, user_id: str):
        """Reset rate limit counter for a specific user."""
        with self._lock:
            if user_id in self.user_windows:
                del self.user_windows[user_id]

    def get_stats(self, user_id: str = "default") -> dict:
        """Get current rate limit stats for a user."""
        now = time.time()
        with self._lock:
            window = self.user_windows[user_id]
            # Filter out expired entries
            active = [ts for ts in window if now - ts < self.window_seconds]
            return {
                "user_id": user_id,
                "requests_in_window": len(active),
                "max_requests": self.max_requests,
                "window_seconds": self.window_seconds,
            }


class RateLimitResult:
    """Result of a rate limit check."""
    def __init__(self, allowed: bool, wait_time: float = 0.0,
                 blocked: bool = False, reason: str = ""):
        self.allowed = allowed
        self.wait_time = wait_time
        self.blocked = blocked
        self.reason = reason

    def __repr__(self):
        if self.blocked:
            return f"BLOCKED (wait {self.wait_time:.1f}s: {self.reason})"
        return "ALLOWED"


# ============================================================
# Quick tests
# ============================================================

def test_rate_limiter():
    """Test the rate limiter with sample scenarios."""
    limiter = RateLimiter(max_requests=5, window_seconds=60)
    
    print("Testing RateLimiter (max=5 req/min):")
    print("=" * 60)
    
    # Simulate 7 rapid requests
    for i in range(1, 8):
        allowed, wait = limiter.check("user_test")
        result = RateLimitResult(allowed, wait, not allowed, "Rate limit exceeded" if not allowed else "")
        print(f"  Request #{i}: {result}")
    
    print("\n" + "=" * 60)
    
    # Test different users
    print("\nTesting different users:")
    for user in ["alice", "bob", "charlie"]:
        allowed, wait = limiter.check(user)
        print(f"  {user}: {'ALLOWED' if allowed else f'BLOCKED (wait {wait:.1f}s)'}")
    
    print("\n" + "=" * 60)
    stats = limiter.get_stats("user_test")
    print(f"\nStats for user_test: {stats}")


if __name__ == "__main__":
    test_rate_limiter()