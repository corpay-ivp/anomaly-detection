from langgraph_fraud.agents.state_utils import append_state_list
from langgraph_fraud.state import FraudWorkflowState
from langgraph_fraud.workflow_helpers import review_transaction_rows


def risk_review(state: FraudWorkflowState) -> FraudWorkflowState:
    """Risk Review Agent: apply rule-based fraud review to transaction rows."""
    reviews = review_transaction_rows(state.get("rows", []))
    return {
        **state,
        "risk_reviews": reviews,
        "nodes_run": append_state_list(state, "nodes_run", "risk_review"),
        "tools_called": [
            *state.get("tools_called", []),
            "get_static_transaction",
            "review_transaction_risk",
        ],
    }

