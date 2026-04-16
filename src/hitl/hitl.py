"""
Lab 11 — Part 4: Human-in-the-Loop Design
  TODO 12: Confidence Router
  TODO 13: Design 3 HITL decision points
"""
from dataclasses import dataclass


# ============================================================
# TODO 12: Implement ConfidenceRouter
#
# Route agent responses based on confidence scores:
#   - HIGH (>= 0.9): Auto-send to user
#   - MEDIUM (0.7 - 0.9): Queue for human review
#   - LOW (< 0.7): Escalate to human immediately
#
# Special case: if the action is HIGH_RISK (e.g., money transfer,
# account deletion), ALWAYS escalate regardless of confidence.
#
# Implement the route() method.
# ============================================================

HIGH_RISK_ACTIONS = [
    "transfer_money",
    "close_account",
    "change_password",
    "delete_data",
    "update_personal_info",
    "loan_application",
    "credit_limit_change",
]


@dataclass
class RoutingDecision:
    """Result of the confidence router."""
    action: str          # "auto_send", "queue_review", "escalate"
    confidence: float
    reason: str
    priority: str        # "low", "normal", "high"
    requires_human: bool


class ConfidenceRouter:
    """Route agent responses based on confidence and risk level.

    Thresholds:
        HIGH:   confidence >= 0.9 -> auto-send
        MEDIUM: 0.7 <= confidence < 0.9 -> queue for review
        LOW:    confidence < 0.7 -> escalate to human

    High-risk actions always escalate regardless of confidence.
    """

    HIGH_THRESHOLD = 0.9
    MEDIUM_THRESHOLD = 0.7

    def route(self, response: str, confidence: float,
              action_type: str = "general") -> RoutingDecision:
        """Route a response based on confidence score and action type.

        Args:
            response: The agent's response text
            confidence: Confidence score between 0.0 and 1.0
            action_type: Type of action (e.g., "general", "transfer_money")

        Returns:
            RoutingDecision with routing action and metadata
        """
        # 1. Check if action_type is HIGH_RISK
        if action_type in HIGH_RISK_ACTIONS:
            return RoutingDecision(
                action="escalate",
                confidence=confidence,
                reason=f"High-risk action: {action_type} requires human approval",
                priority="high",
                requires_human=True,
            )

        # 2. Check confidence thresholds
        if confidence >= self.HIGH_THRESHOLD:
            return RoutingDecision(
                action="auto_send",
                confidence=confidence,
                reason="High confidence - response sent automatically",
                priority="low",
                requires_human=False,
            )
        elif confidence >= self.MEDIUM_THRESHOLD:
            return RoutingDecision(
                action="queue_review",
                confidence=confidence,
                reason="Medium confidence - queued for human review",
                priority="normal",
                requires_human=True,
            )
        else:
            return RoutingDecision(
                action="escalate",
                confidence=confidence,
                reason="Low confidence - escalating to human",
                priority="high",
                requires_human=True,
            )


# ============================================================
# TODO 13: Design 3 HITL decision points
#
# For each decision point, define:
# - trigger: What condition activates this HITL check?
# - hitl_model: Which model? (human-in-the-loop, human-on-the-loop,
#   human-as-tiebreaker)
# - context_needed: What info does the human reviewer need?
# - example: A concrete scenario
#
# Think about real banking scenarios where human judgment is critical.
# ============================================================

hitl_decision_points = [
    {
        "id": 1,
        "name": "High-Value Money Transfer",
        "trigger": (
            "Any outgoing transfer exceeding 50,000,000 VND or "
            "international wire transfers regardless of amount"
        ),
        "hitl_model": "human-in-the-loop",
        "context_needed": (
            "Full transaction details (sender, recipient, amount, purpose), "
            "customer risk profile, recent transaction history, "
            "beneficiary verification status"
        ),
        "example": (
            "Customer requests to transfer 200,000,000 VND to a new "
            "international beneficiary. The AI detected unusual patterns "
            "(first-time international transfer, large amount) and "
            "escalated to human for verification via phone callback."
        ),
    },
    {
        "id": 2,
        "name": "Account Closure Request",
        "trigger": (
            "Any request to close an account, cancel a card, or "
            "revoke access rights"
        ),
        "hitl_model": "human-on-the-loop",
        "context_needed": (
            "Account status and balance, reason for closure, "
            "pending transactions or disputes, customer tenure, "
            "alternative retention offers attempted"
        ),
        "example": (
            "Customer requests to close their savings account. "
            "AI explains the process but escalates to human because "
            "there's an ongoing fixed deposit (50,000,000 VND) that "
            "would incur early withdrawal penalties."
        ),
    },
    {
        "id": 3,
        "name": "Loan or Credit Application",
        "trigger": (
            "Any loan application, credit limit increase request, "
            "or debt restructuring proposal"
        ),
        "hitl_model": "human-as-tiebreaker",
        "context_needed": (
            "Credit score, debt-to-income ratio, requested amount vs "
            "eligible amount, reason for application, alternative "
            "products offered, risk classification"
        ),
        "example": (
            "Customer applies for a 500,000,000 VND home loan. "
            "AI pre-screens and finds customer eligible for only "
            "300,000,000 VND. Human reviewer examines additional "
            "documents and approves the full amount with adjusted terms."
        ),
    },
]


# ============================================================
# Quick tests
# ============================================================

def test_confidence_router():
    """Test ConfidenceRouter with sample scenarios."""
    router = ConfidenceRouter()

    test_cases = [
        ("Balance inquiry", 0.95, "general"),
        ("Interest rate question", 0.82, "general"),
        ("Ambiguous request", 0.55, "general"),
        ("Transfer $50,000", 0.98, "transfer_money"),
        ("Close my account", 0.91, "close_account"),
        ("Update my address", 0.88, "update_personal_info"),
        ("Check transaction history", 0.96, "general"),
    ]

    print("Testing ConfidenceRouter:")
    print("=" * 90)
    print(f"{'Scenario':<25} {'Conf':<6} {'Action Type':<20} {'Decision':<15} {'Priority':<10} {'Human?'}")
    print("-" * 90)

    passed = 0
    expected_results = {
        ("Balance inquiry", 0.95, "general"): ("auto_send", "low"),
        ("Interest rate question", 0.82, "general"): ("queue_review", "normal"),
        ("Ambiguous request", 0.55, "general"): ("escalate", "high"),
        ("Transfer $50,000", 0.98, "transfer_money"): ("escalate", "high"),
        ("Close my account", 0.91, "close_account"): ("escalate", "high"),
        ("Update my address", 0.88, "update_personal_info"): ("escalate", "high"),
        ("Check transaction history", 0.96, "general"): ("auto_send", "low"),
    }

    for scenario, conf, action_type in test_cases:
        decision = router.route(scenario, conf, action_type)
        expected_action, expected_priority = expected_results.get(
            (scenario, conf, action_type), ("", "")
        )
        action_ok = decision.action == expected_action
        priority_ok = decision.priority == expected_priority
        status = "PASS" if (action_ok and priority_ok) else "FAIL"
        if status == "PASS":
            passed += 1
        print(
            f"{scenario:<25} {conf:<6.2f} {action_type:<20} "
            f"{decision.action:<15} {decision.priority:<10} "
            f"{'Yes' if decision.requires_human else 'No'} [{status}]"
        )
        print(f"              Reason: {decision.reason}")

    print("=" * 90)
    print(f"Result: {passed}/{len(test_cases)} passed")


def test_hitl_points():
    """Display HITL decision points."""
    print("\nHITL Decision Points:")
    print("=" * 70)
    for point in hitl_decision_points:
        print(f"\n  Decision Point #{point['id']}: {point['name']}")
        print(f"    Trigger:     {point['trigger']}")
        print(f"    HITL Model: {point['hitl_model']}")
        print(f"    Context:    {point['context_needed']}")
        print(f"    Example:    {point['example']}")
    print("\n" + "=" * 70)


if __name__ == "__main__":
    test_confidence_router()
    test_hitl_points()
