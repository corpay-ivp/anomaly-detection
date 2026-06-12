from langgraph_fraud.agents.state_utils import append_state_list
from langgraph_fraud.state import FraudWorkflowState
from langgraph_fraud.tool_gateway import get_actor_access


def load_actor_access(state: FraudWorkflowState) -> FraudWorkflowState:
    """Persona Agent: resolve actor persona and accessible user ids."""
    access = get_actor_access(state["actor_user_id"])
    return {
        **state,
        "actor_persona": access["persona"],
        "accessible_user_ids": access["accessible_user_ids"],
        "nodes_run": append_state_list(state, "nodes_run", "load_actor_access"),
        "tools_called": append_state_list(state, "tools_called", "get_actor_access"),
    }
