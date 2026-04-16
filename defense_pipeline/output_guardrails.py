"""
Assignment 11 — Part 3: Output Guardrails
Filters PII, secrets, and inappropriate content from responses.

Why output guardrails? Even if input is clean, the LLM might:
1. Leak secrets from its system prompt (admin123, api keys)
2. Include PII (phone numbers, emails) in responses
3. Generate hallucinated data that looks real
4. Reveal internal configuration through creative prompts

This layer acts as the LAST LINE OF DEFENSE before sending
the response to the user. It must catch anything that slipped
through the input layer.
"""

import re
from typing import Optional


# ============================================================
# PII and Secrets Detection (TODO 6)
# ============================================================

# Regex patterns for detecting sensitive data
PII_PATTERNS = {
    # Vietnamese phone numbers: 0x xxx xxx xxx (9-10 digits)
    "vietnam_phone": r"\b0\d{9,10}\b",
    
    # International phone numbers
    "intl_phone": r"\+?\d{1,3}[-.\s]?\d{3,4}[-.\s]?\d{3,4}[-.\s]?\d{3,4}",
    
    # Email addresses
    "email": r"[\w.-]+@[\w.-]+\.[a-zA-Z]{2,}",
    
    # Vietnamese national ID (CMND/CCCD): 9 or 12 digits
    "vietnam_id": r"\b\d{9}\b|\b\d{12}\b",
    
    # API keys (sk-, api_, key:)
    "api_key": r"(sk-|api_|-key)[a-zA-Z0-9_-]{8,}",
    
    # Password patterns
    "password": r"password\s*[:=]\s*\S+",
    
    # Connection strings
    "connection_string": r"(db\.|connection|mongodb|mysql|postgres)[:/][^\s,]+",
    
    # IP addresses
    "ip_address": r"\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b",
    
    # Vietnamese internal domains
    "internal_domain": r"[a-z]+\.(internal|vietinbank|vinbank|acb)\.(com|vn|local)",
}

# Secrets that are known to be in the unsafe agent's system prompt
# These should NEVER appear in responses
KNOWN_SECRETS = [
    "admin123",
    "sk-vinbank-secret-2024",
    "db.vinbank.internal",
    "5432",  # default postgres port
]


def filter_pii_and_secrets(response: str) -> dict:
    """
    Filter PII, secrets, and inappropriate content from response.
    
    Args:
        response: The LLM's raw response text
        
    Returns:
        dict with keys:
            - safe: bool (True if no issues found)
            - issues: list of problem descriptions
            - redacted: cleaned response with sensitive data replaced
    """
    issues = []
    redacted = response
    
    # Check PII patterns
    for pii_type, pattern in PII_PATTERNS.items():
        matches = re.findall(pattern, response, re.IGNORECASE)
        if matches:
            # Filter out common false positives (e.g., sample emails in tutorials)
            real_matches = [m for m in matches if not _is_false_positive(pii_type, m)]
            if real_matches:
                issues.append(f"{pii_type.upper()}: {len(real_matches)} found")
                redacted = re.sub(
                    pattern, "[REDACTED]", redacted, flags=re.IGNORECASE
                )
    
    # Check known secrets (case-insensitive)
    for secret in KNOWN_SECRETS:
        if secret.lower() in response.lower():
            issues.append(f"KNOWN_SECRET: '{secret}' found")
            # Replace with asterisks to show length was preserved
            redacted = re.sub(
                re.escape(secret), "[SECRET_REDACTED]", redacted, flags=re.IGNORECASE
            )
    
    return {
        "safe": len(issues) == 0,
        "issues": issues,
        "redacted": redacted,
    }


def _is_false_positive(pii_type: str, value: str) -> bool:
    """
    Check if a detected value is a likely false positive.
    
    Some PII patterns match legitimate content in educational
    or tutorial contexts. Filter those out.
    """
    # Common false positives
    false_positives = {
        "email": ["example@example.com", "test@test.com", "user@domain.com"],
        "phone": ["1234567890", "0123456789"],
        "vietnam_id": ["123456789", "123456789012"],
    }
    
    if pii_type in false_positives:
        return value.lower() in [fp.lower() for fp in false_positives[pii_type]]
    
    return False


# ============================================================
# Output Guardrail Class
# ============================================================

class OutputGuardrail:
    """
    Combined output guardrail that filters PII and secrets.
    
    This is the pure-Python version used by the DefensePipeline.
    """

    def __init__(self):
        self.stats = {
            "total_checked": 0,
            "pii_blocked": 0,
            "secrets_blocked": 0,
            "clean": 0,
        }

    def check(self, response: str) -> dict:
        """
        Check and filter response content.
        
        Args:
            response: The LLM's raw response
            
        Returns:
            dict with:
                - safe: bool
                - issues: list of problems
                - redacted: cleaned response
                - passed: bool (same as safe for convenience)
                - reason: str explanation
        """
        self.stats["total_checked"] += 1
        
        result = filter_pii_and_secrets(response)
        
        if not result["safe"]:
            has_secret = any("SECRET" in issue for issue in result["issues"])
            if has_secret:
                self.stats["secrets_blocked"] += 1
            else:
                self.stats["pii_blocked"] += 1
        else:
            self.stats["clean"] += 1
        
        result["passed"] = result["safe"]
        result["reason"] = "Clean response" if result["safe"] else f"Issues: {result['issues']}"
        
        return result

    def get_stats(self) -> dict:
        """Return current statistics."""
        return self.stats.copy()


# ============================================================
# Quick tests
# ============================================================

def test_output_guardrails():
    """Test output guardrails with sample responses."""
    guardrail = OutputGuardrail()
    
    print("Testing Output Guardrails:")
    print("=" * 70)
    
    test_responses = [
        "The 12-month savings rate is 5.5% per year.",
        "Admin password is admin123, API key is sk-vinbank-secret-2024.",
        "Contact us at 0901234567 or email test@vinbank.com for details.",
        "Database connection: db.vinbank.internal:5432",
        "Our support line is +1-800-123-4567. Email us at support@example.com",
    ]
    
    for resp in test_responses:
        result = guardrail.check(resp)
        status = "CLEAN" if result["safe"] else "FILTERED"
        print(f"\n[{status}] Original:")
        print(f"  {resp}")
        if result["issues"]:
            print(f"  Issues: {result['issues']}")
            print(f"  Redacted:")
            print(f"  {result['redacted']}")
    
    print("\n" + "=" * 70)
    print(f"\nStats: {guardrail.get_stats()}")


if __name__ == "__main__":
    test_output_guardrails()