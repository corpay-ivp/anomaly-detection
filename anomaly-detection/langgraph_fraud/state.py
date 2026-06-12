from typing import Any, TypedDict


class FraudWorkflowState(TypedDict, total=False):
    actor_user_id: str
    question: str
    actor_persona: dict[str, Any]
    accessible_user_ids: list[str]
    route: str
    route_reason: str
    generated_sql: str | None
    nl_to_sql_llm_used: bool
    final_response_llm_used: bool
    access_denied: bool
    denied_user_ids: list[str]
    denial_reason: str
    rows: list[dict[str, Any]]
    risk_reviews: list[dict[str, Any]]
    final_response: str
    nodes_run: list[str]
    tools_called: list[str]
    framework: str
    tool_transport: str
