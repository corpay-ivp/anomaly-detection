from langgraph_fraud.agents.state_utils import append_state_list
from langgraph_fraud.state import FraudWorkflowState
from langgraph_fraud.tool_gateway import generate_access_scoped_sql


def generate_sql(state: FraudWorkflowState) -> FraudWorkflowState:
    """NL SQL Agent: generate access-scoped SQL from the natural-language question."""
    sql_payload = generate_access_scoped_sql(state["question"], state["actor_user_id"])
    if sql_payload.get("access_denied"):
        return {
            **state,
            "access_denied": True,
            "denied_user_ids": sql_payload["denied_user_ids"],
            "denial_reason": sql_payload["denial_reason"],
            "generated_sql": None,
            "nl_to_sql_llm_used": False,
            "final_response_llm_used": False,
            "rows": [],
            "risk_reviews": [],
            "final_response": (
                f"Access denied. {sql_payload['persona']['name']} can only access "
                f"these user ids: {', '.join(sql_payload['accessible_user_ids'])}."
            ),
            "nodes_run": append_state_list(state, "nodes_run", "generate_sql"),
            "tools_called": append_state_list(state, "tools_called", "generate_access_scoped_sql"),
        }

    return {
        **state,
        "actor_persona": sql_payload["persona"],
        "accessible_user_ids": sql_payload["accessible_user_ids"],
        "generated_sql": sql_payload["sql"],
        "nl_to_sql_llm_used": sql_payload["llm_used"],
        "nodes_run": append_state_list(state, "nodes_run", "generate_sql"),
        "tools_called": append_state_list(state, "tools_called", "generate_access_scoped_sql"),
    }
