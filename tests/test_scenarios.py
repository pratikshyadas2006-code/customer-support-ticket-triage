import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from support_triage.workflow import classification_agent, new_ticket, retrieval_agent, resolution_agent, escalation_agent

SCENARIOS = [
    ("My package is late", "delivery", False),
    ("I want a refund", "refund", False),
    ("I need to return an item", "return", False),
    ("The item arrived broken", "damaged item", True),
    ("I was charged twice", "payment", True),
    ("Someone hacked my account", "account security", True),
    ("I am upset nobody replied", "complaint", False),
    ("Where is my tracking package", "delivery", False),
    ("I forgot my password", "account security", True),
    ("My payment failed", "payment", True),
]

def run_scenario(message):
    state = new_ticket(message)
    classification_agent(state)
    retrieval_agent(state)
    resolution_agent(state)
    escalation_agent(state)
    return state

def test_at_least_10_scenarios():
    assert len(SCENARIOS) >= 10
    for message, expected_category, expected_escalation in SCENARIOS:
        state = run_scenario(message)
        assert state["category"] == expected_category, (message, state["category"])
        assert bool(state["requires_escalation"]) == expected_escalation, message
        assert state.get("draft_response")
        assert state.get("retrieved_articles") is not None

def test_sensitive_security_message_escalates():
    state = run_scenario("Someone hacked my account")
    assert state["priority"] == "high"
    assert state["requires_escalation"] is True
