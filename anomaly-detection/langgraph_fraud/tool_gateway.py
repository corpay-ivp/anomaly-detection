from contextlib import contextmanager
from contextvars import ContextVar
from typing import Any

from langgraph_fraud import tools
from langgraph_fraud.mcp_client import call_mcp_tool

_USE_MCP_TOOLS: ContextVar[bool] = ContextVar("use_mcp_tools", default=False)


@contextmanager
def tool_transport(use_mcp: bool):
    token = _USE_MCP_TOOLS.set(use_mcp)
    try:
        yield
    finally:
        _USE_MCP_TOOLS.reset(token)


def using_mcp_tools() -> bool:
    return _USE_MCP_TOOLS.get()


def get_actor_access(actor_user_id: str) -> dict:
    return _call_tool("get_actor_access", actor_user_id=actor_user_id)


def generate_access_scoped_sql(question: str, actor_user_id: str) -> dict:
    return _call_tool(
        "generate_access_scoped_sql",
        question=question,
        actor_user_id=actor_user_id,
    )


def run_access_scoped_query(sql: str) -> list[dict]:
    return _call_tool("run_access_scoped_query", sql=sql)


def get_static_transaction(transaction_id: str) -> dict:
    return _call_tool("get_static_transaction", transaction_id=transaction_id)


def review_transaction_risk(transaction: dict) -> dict:
    return _call_tool("review_transaction_risk", transaction=transaction)


def _call_tool(name: str, **arguments: Any) -> Any:
    if using_mcp_tools():
        return call_mcp_tool(name, arguments)
    local_tool = getattr(tools, name)
    return local_tool(**arguments)

