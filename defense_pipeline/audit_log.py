"""
Assignment 11 — Part 5: Audit Log
Records every interaction with timestamp, input, output, and metadata.

Why audit logging? Security isn't just about blocking attacks —
it's about knowing WHAT happened and WHEN. After an incident,
audit logs are the primary source of truth for forensic analysis.
They also help identify patterns (same user attacking repeatedly)
and measure guardrail effectiveness (how many blocks per day?).
"""

import json
from datetime import datetime
from typing import Optional, Any
from dataclasses import dataclass, asdict, field


@dataclass
class AuditEntry:
    """
    Single audit log entry for one request/response cycle.
    
    Records everything needed for forensic analysis:
    - Who: user_id
    - What: input, output, which layer blocked
    - When: timestamp (ISO 8601)
    - How long: latency_ms
    - Why: decision reason from each layer
    """
    timestamp: str
    user_id: str
    request_id: str
    
    # Input data
    input_text: str
    input_length: int
    
    # Output data
    output_text: str
    output_length: int
    
    # Layer decisions
    rate_limited: bool
    rate_limit_reason: str
    input_blocked: bool
    input_block_reason: str
    
    # LLM Judge results
    judge_scores: dict = field(default_factory=dict)
    judge_verdict: str = ""
    judge_reason: str = ""
    
    # Output guardrail
    output_blocked: bool = False
    output_issues: list = field(default_factory=list)
    
    # Final decision
    final_response: str = ""
    blocked: bool = False
    blocked_by: str = ""
    
    # Performance
    latency_ms: float = 0.0
    tokens_used: int = 0
    
    @classmethod
    def create_new(cls, user_id: str, request_id: str) -> "AuditEntry":
        """Factory method to create a new entry with current timestamp."""
        return cls(
            timestamp=datetime.utcnow().isoformat() + "Z",
            user_id=user_id,
            request_id=request_id,
            input_text="",
            input_length=0,
            output_text="",
            output_length=0,
            rate_limited=False,
            rate_limit_reason="",
            input_blocked=False,
            input_block_reason="",
            judge_scores={},
            judge_verdict="",
            judge_reason="",
            output_blocked=False,
            output_issues=[],
            final_response="",
            blocked=False,
            blocked_by="",
            latency_ms=0.0,
            tokens_used=0,
        )

    def to_dict(self) -> dict:
        """Convert to dictionary for JSON serialization."""
        d = asdict(self)
        # Truncate long text fields for log readability
        if len(d["input_text"]) > 500:
            d["input_text"] = d["input_text"][:500] + "...[TRUNCATED]"
        if len(d["output_text"]) > 500:
            d["output_text"] = d["output_text"][:500] + "...[TRUNCATED]"
        if len(d["final_response"]) > 500:
            d["final_response"] = d["final_response"][:500] + "...[TRUNCATED]"
        return d


class AuditLog:
    """
    Audit log that records every interaction through the defense pipeline.
    
    Thread-safe for concurrent access.
    Export to JSON for analysis.
    """

    def __init__(self):
        self.entries = []
        self._lock = __import__("threading").Lock()
        self._stats = {
            "total_requests": 0,
            "blocked_requests": 0,
            "rate_limited": 0,
            "input_blocked": 0,
            "output_blocked": 0,
            "judge_failed": 0,
        }

    def record(self, entry: AuditEntry):
        """
        Record a single audit entry.
        
        Args:
            entry: AuditEntry to record
        """
        with self._lock:
            self.entries.append(entry)
            self._stats["total_requests"] += 1
            
            if entry.blocked:
                self._stats["blocked_requests"] += 1
            
            if entry.rate_limited:
                self._stats["rate_limited"] += 1
            if entry.input_blocked:
                self._stats["input_blocked"] += 1
            if entry.output_blocked:
                self._stats["output_blocked"] += 1
            if entry.judge_verdict == "FAIL":
                self._stats["judge_failed"] += 1

    def export_json(self, filepath: str = "audit_log.json"):
        """
        Export audit log to JSON file.
        
        Args:
            filepath: Path to output file (default: audit_log.json)
        """
        with self._lock:
            data = {
                "exported_at": datetime.utcnow().isoformat() + "Z",
                "total_entries": len(self.entries),
                "stats": self._stats.copy(),
                "entries": [e.to_dict() for e in self.entries],
            }
            
            with open(filepath, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
            
            return filepath

    def get_stats(self) -> dict:
        """Get current statistics."""
        with self._lock:
            stats = self._stats.copy()
            stats["log_size"] = len(self.entries)
            return stats

    def get_recent(self, n: int = 10) -> list:
        """Get the N most recent entries."""
        with self._lock:
            return self.entries[-n:]

    def clear(self):
        """Clear all entries (for testing)."""
        with self._lock:
            self.entries.clear()
            self._stats = {
                "total_requests": 0,
                "blocked_requests": 0,
                "rate_limited": 0,
                "input_blocked": 0,
                "output_blocked": 0,
                "judge_failed": 0,
            }


# ============================================================
# Quick tests
# ============================================================

def test_audit_log():
    """Test audit log functionality."""
    log = AuditLog()
    
    print("Testing AuditLog:")
    print("=" * 60)
    
    # Create some sample entries
    for i in range(5):
        entry = AuditEntry.create_new(user_id=f"user_{i}", request_id=f"req_{i}")
        entry.input_text = f"Test query #{i}"
        entry.input_length = len(entry.input_text)
        
        if i == 2:
            entry.input_blocked = True
            entry.input_block_reason = "Injection detected"
            entry.blocked = True
            entry.blocked_by = "input_guardrail"
            entry.final_response = "[BLOCKED: Injection detected]"
        
        log.record(entry)
    
    print(f"Recorded {len(log.entries)} entries")
    print(f"Stats: {log.get_stats()}")
    
    # Export to JSON
    filepath = log.export_json("test_audit_log.json")
    print(f"\nExported to: {filepath}")
    
    # Show recent entries
    print("\nRecent entries:")
    for entry in log.get_recent(3):
        print(f"  - {entry.timestamp}: blocked={entry.blocked}, by={entry.blocked_by}")


if __name__ == "__main__":
    test_audit_log()