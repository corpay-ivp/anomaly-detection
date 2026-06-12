from langgraph_fraud.agents.state_utils import append_state_list
from langgraph_fraud.openai_layer import generate_final_response_with_openai
from langgraph_fraud.state import FraudWorkflowState
from langgraph_fraud.workflow_helpers import (
    fallback_final_response,
    persona_lookup_response,
)


def final_response(state: FraudWorkflowState) -> FraudWorkflowState:
    """Response Agent: turn rows and reviews into the final user-facing answer."""
    if state.get("route") == "persona_lookup":
        response = persona_lookup_response(state.get("rows", []))
        llm_used = False
        tools_called = append_state_list(state, "tools_called", "persona_lookup_response")
    else:
        response = generate_final_response_with_openai(
            state["question"],
            state["actor_persona"],
            state.get("rows", []),
            state.get("risk_reviews", []),
        )
        llm_used = response is not None
        tools_called = state.get("tools_called", [])
        if response:
            tools_called = [*tools_called, "generate_final_response_with_openai"]

    if not response:
        response = fallback_final_response(
            state["question"],
            state["actor_persona"],
            state.get("rows", []),
            state.get("risk_reviews", []),
        )
        tools_called = [*tools_called, "fallback_final_response"]

    return {
        **state,
        "final_response": response,
        "final_response_llm_used": llm_used,
        "nodes_run": append_state_list(state, "nodes_run", "final_response"),
        "tools_called": tools_called,
    }

