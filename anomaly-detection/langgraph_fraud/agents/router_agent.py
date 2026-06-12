from langgraph_fraud.agents.state_utils import append_state_list
from langgraph_fraud.state import FraudWorkflowState
from langgraph_fraud.workflow_helpers import classify_route


def route_question(state: FraudWorkflowState) -> FraudWorkflowState:
    """Router Agent: choose the route for the user's question."""
    route = classify_route(state["question"])
    return {
        **state,
        "route": route["route"],
        "route_reason": route["reason"],
        "nodes_run": append_state_list(state, "nodes_run", "route_question"),
        "tools_called": append_state_list(state, "tools_called", "classify_route"),
    }

