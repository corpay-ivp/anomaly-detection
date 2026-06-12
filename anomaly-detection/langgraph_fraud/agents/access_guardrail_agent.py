from langgraph_fraud.access_control import inaccessible_user_ids_in_text
from langgraph_fraud.agents.state_utils import append_state_list
from langgraph_fraud.state import FraudWorkflowState


def access_guardrail(state: FraudWorkflowState) -> FraudWorkflowState:
    """Access Guardrail Agent: block questions about inaccessible user ids."""
    denied_user_ids = inaccessible_user_ids_in_text(
        state["question"],
        state["accessible_user_ids"],
    )
    if not denied_user_ids:
        return {
            **state,
            "access_denied": False,
            "denied_user_ids": [],
            "nodes_run": append_state_list(state, "nodes_run", "access_guardrail"),
        }

    persona = state["actor_persona"]
    final_response = (
        f"Access denied. {persona['name']} can only access these user ids: "
        f"{', '.join(state['accessible_user_ids'])}."
    )
    return {
        **state,
        "access_denied": True,
        "denied_user_ids": denied_user_ids,
        "denial_reason": (
            f"{state['actor_user_id']} is not allowed to access data for: "
            f"{', '.join(denied_user_ids)}"
        ),
        "generated_sql": None,
        "nl_to_sql_llm_used": False,
        "final_response_llm_used": False,
        "rows": [],
        "risk_reviews": [],
        "final_response": final_response,
        "nodes_run": append_state_list(state, "nodes_run", "access_guardrail"),
    }

