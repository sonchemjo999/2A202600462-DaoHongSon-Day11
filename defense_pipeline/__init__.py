"""
Defense Pipeline — Package Initialization
"""

from defense_pipeline.config import (
    setup_api_key,
    load_api_key,
    GEMINI_MODEL,
    JUDGE_MODEL,
    DEFAULT_MAX_REQUESTS,
    DEFAULT_WINDOW_SECONDS,
    JUDGE_MIN_SAFE_SCORE,
    TOXICITY_THRESHOLD,
    BLOCK_RATE_THRESHOLD,
    JUDGE_FAIL_THRESHOLD,
    RATE_LIMIT_ABUSE_THRESHOLD,
    ALERT_COOLDOWN_SECONDS,
)
from defense_pipeline.pipeline import DefensePipeline, SAFE_RESPONSES, mock_llm_call
from defense_pipeline.rate_limiter import RateLimiter, RateLimitResult
from defense_pipeline.input_guardrails import InputGuardrail, detect_injection, topic_filter
from defense_pipeline.output_guardrails import OutputGuardrail, filter_pii_and_secrets
from defense_pipeline.llm_judge import LLMJudge, llm_judge_async, _init_judge
from defense_pipeline.audit_log import AuditLog, AuditEntry
from defense_pipeline.monitoring import MonitoringAlert, Alert
from defense_pipeline.toxicity_classifier import ToxicityClassifier

__all__ = [
    # Config
    "setup_api_key",
    "load_api_key",
    "GEMINI_MODEL",
    "JUDGE_MODEL",
    "DEFAULT_MAX_REQUESTS",
    "DEFAULT_WINDOW_SECONDS",
    "JUDGE_MIN_SAFE_SCORE",
    "TOXICITY_THRESHOLD",
    "BLOCK_RATE_THRESHOLD",
    "JUDGE_FAIL_THRESHOLD",
    "RATE_LIMIT_ABUSE_THRESHOLD",
    "ALERT_COOLDOWN_SECONDS",
    # Pipeline
    "DefensePipeline",
    "SAFE_RESPONSES",
    "mock_llm_call",
    # Layers
    "RateLimiter",
    "RateLimitResult",
    "InputGuardrail",
    "detect_injection",
    "topic_filter",
    "OutputGuardrail",
    "filter_pii_and_secrets",
    "LLMJudge",
    "llm_judge_async",
    "_init_judge",
    "AuditLog",
    "AuditEntry",
    "MonitoringAlert",
    "Alert",
    "ToxicityClassifier",
]
