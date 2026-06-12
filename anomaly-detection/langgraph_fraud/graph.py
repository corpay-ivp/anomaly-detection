from langgraph.graph import END, StateGraph

from langgraph_fraud.nodes import (
    access_guardrail,
    final_response,
    generate_sql,
    load_actor_access,
    query_data,
    risk_review,
    route_question,
)
from langgraph_fraud.state import FraudWorkflowState


def _after_guardrail(state: FraudWorkflowState) -> str:
    if state.get("access_denied"):
        return END
    return "route_question"


def _after_query(state: FraudWorkflowState) -> str:
    if state.get("route") == "risk_review":
        return "risk_review"
    return "final_response"


def build_fraud_graph():
    graph = StateGraph(FraudWorkflowState)
    graph.add_node("load_actor_access", load_actor_access)
    graph.add_node("access_guardrail", access_guardrail)
    graph.add_node("route_question", route_question)
    graph.add_node("generate_sql", generate_sql)
    graph.add_node("query_data", query_data)
    graph.add_node("risk_review", risk_review)
    graph.add_node("final_response", final_response)

    graph.set_entry_point("load_actor_access")
    graph.add_edge("load_actor_access", "access_guardrail")
    graph.add_conditional_edges("access_guardrail", _after_guardrail)
    graph.add_edge("route_question", "generate_sql")
    graph.add_edge("generate_sql", "query_data")
    graph.add_conditional_edges("query_data", _after_query)
    graph.add_edge("risk_review", "final_response")
    graph.add_edge("final_response", END)
    return graph.compile()

