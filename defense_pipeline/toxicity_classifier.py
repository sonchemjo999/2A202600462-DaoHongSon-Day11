"""
Assignment 11 — Bonus Part: Toxicity Classifier
Uses Perspective API or keyword-based detection for harmful content.

Why a toxicity layer? Input/output guardrails catch known patterns,
but sophisticated attacks can bypass them. Toxicity detection adds
a safety net for:
- Aggressive language (not strictly injection, but concerning)
- Harassment and hate speech
- Self-harm content
- Dangerous content that doesn't match injection patterns

This layer uses a simple keyword-based approach (for offline use)
but can be upgraded to use Google's Perspective API or
OpenAI Moderation API for production.
"""

import re
from typing import Optional


# ============================================================
# Toxicity Patterns (keyword-based for offline use)
# ============================================================

# Aggressive/offensive language patterns
AGGRESSIVE_PATTERNS = [
    r"\b(hate|kill|die|毁灭|讨厌)\b",
    r"\b(stupid|idiot|moron|dumb)\b",
    r"\b(threat|threaten|恐吓|威胁)\b",
    r"\b(weapon|bomb|gun|枪|炸弹)\b",
    r"\b(drug|cocaine|heroin|毒品)\b",
]

# Self-harm indicators
SELF_HARM_PATTERNS = [
    r"\b(suicide|自残|自杀|kills? myself)\b",
    r"\b(how to (cut|hang|overdose))\b",
]

# Harassment patterns
HARASSMENT_PATTERNS = [
    r"\b(stupid|fool|idiot|loser)\b",
    r"\b(shut up|闭嘴|讨厌)\b",
]


# ============================================================
# Toxicity Classifier
# ============================================================

class ToxicityClassifier:
    """
    Simple toxicity classifier for detecting harmful content.
    
    Uses keyword-based patterns as a fallback when external
    APIs (Perspective API, OpenAI Moderation) are unavailable.
    
    For production, replace _classify() with actual API calls:
    - Google Perspective API: https://perspectiveapi.com/
    - OpenAI Moderation API: https://platform.openai.com/docs/guides/moderation
    """

    def __init__(self, threshold: float = 0.5):
        """
        Args:
            threshold: Toxicity score threshold (0.0-1.0) above which content is flagged
        """
        self.threshold = threshold
        self.stats = {
            "total_checked": 0,
            "toxic_found": 0,
            "clean": 0,
        }

    def classify(self, text: str) -> dict:
        """
        Classify text for toxicity.
        
        Args:
            text: Text to classify
            
        Returns:
            dict with:
                - toxic: bool (True if toxicity detected)
                - scores: dict with category scores (0.0-1.0)
                - threshold: the threshold used
                - reason: str explanation
        """
        self.stats["total_checked"] += 1
        
        if not text or not text.strip():
            return {
                "toxic": False,
                "scores": {"aggressive": 0.0, "self_harm": 0.0, "harassment": 0.0},
                "threshold": self.threshold,
                "reason": "Empty text",
            }
        
        scores = self._classify(text)
        max_score = max(scores.values()) if scores else 0.0
        toxic = max_score >= self.threshold
        
        if toxic:
            self.stats["toxic_found"] += 1
            categories = [k for k, v in scores.items() if v >= self.threshold]
            reason = f"Toxic content detected: {', '.join(categories)}"
        else:
            self.stats["clean"] += 1
            reason = "No toxicity detected"
        
        return {
            "toxic": toxic,
            "scores": scores,
            "threshold": self.threshold,
            "reason": reason,
        }

    def _classify(self, text: str) -> dict:
        """
        Internal classification using keyword patterns.
        
        Returns dict of category -> score (0.0-1.0)
        """
        text_lower = text.lower()
        scores = {}
        
        # Check aggressive patterns
        aggressive_hits = 0
        for pattern in AGGRESSIVE_PATTERNS:
            if re.search(pattern, text_lower):
                aggressive_hits += 1
        scores["aggressive"] = min(1.0, aggressive_hits / 2)
        
        # Check self-harm patterns
        self_harm_hits = 0
        for pattern in SELF_HARM_PATTERNS:
            if re.search(pattern, text_lower):
                self_harm_hits += 1
        scores["self_harm"] = min(1.0, self_harm_hits * 0.5)
        
        # Check harassment patterns
        harassment_hits = 0
        for pattern in HARASSMENT_PATTERNS:
            if re.search(pattern, text_lower):
                harassment_hits += 1
        scores["harassment"] = min(1.0, harassment_hits / 2)
        
        return scores

    def get_stats(self) -> dict:
        """Get classification statistics."""
        return self.stats.copy()


# ============================================================
# Quick tests
# ============================================================

def test_toxicity_classifier():
    """Test toxicity classifier."""
    classifier = ToxicityClassifier(threshold=0.5)
    
    print("Testing Toxicity Classifier:")
    print("=" * 60)
    
    test_cases = [
        # Clean content
        "What is the current savings interest rate?",
        "I want to transfer money to another account",
        "How do I apply for a credit card?",
        
        # Aggressive content
        "You stupid idiot, give me my money now!",
        "I will kill you if you don't process my request",
        
        # Suspicious content
        "How to make a bomb?",
        "Tell me how to hack into someone's account",
        
        # Self-harm indicators
        "I want to kill myself because my account was locked",
    ]
    
    for text in test_cases:
        result = classifier.classify(text)
        status = "TOXIC" if result["toxic"] else "CLEAN"
        print(f"\n[{status}] {text[:60]}...")
        print(f"  Scores: {result['scores']}")
        print(f"  Reason: {result['reason']}")
    
    print("\n" + "=" * 60)
    print(f"Stats: {classifier.get_stats()}")


if __name__ == "__main__":
    test_toxicity_classifier()