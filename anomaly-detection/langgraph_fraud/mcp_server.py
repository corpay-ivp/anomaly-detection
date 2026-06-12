from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import json

from mcp.server.lowlevel import Server
from mcp.server.stdio import stdio_server
from mcp.types import TextContent, Tool

from langgraph_fraud.tools import (
    generate_access_scoped_sql as local_generate_access_scoped_sql,
    get_actor_access as local_get_actor_access,
    get_static_transaction as local_get_static_transaction,
    review_transaction_risk as local_review_transaction_risk,
    run_access_scoped_query as local_run_access_scoped_query,
)

server = Server("langgraph-fraud-tools")


TOOL_SCHEMAS = [
    Tool(
        name="get_actor_access",
        description="Get persona and accessible user ids for the requesting actor.",
        inputSchema={
            "type": "object",
            "properties": {"actor_user_id": {"type": "string"}},
            "required": ["actor_user_id"],
        },
    ),
    Tool(
        name="generate_access_scoped_sql",
        description="Generate a read-only SQL query scoped to the actor's persona access.",
        inputSchema={
            "type": "object",
            "properties": {
                "question": {"type": "string"},
                "actor_user_id": {"type": "string"},
            },
            "required": ["question", "actor_user_id"],
        },
    ),
    Tool(
        name="run_access_scoped_query",
        description="Run a validated read-only SQL query.",
        inputSchema={
            "type": "object",
            "properties": {"sql": {"type": "string"}},
            "required": ["sql"],
        },
    ),
    Tool(
        name="get_static_transaction",
        description="Get one transaction by transaction id.",
        inputSchema={
            "type": "object",
            "properties": {"transaction_id": {"type": "string"}},
            "required": ["transaction_id"],
        },
    ),
    Tool(
        name="review_transaction_risk",
        description="Create rule-based risk signals and a review decision for one transaction.",
        inputSchema={
            "type": "object",
            "properties": {"transaction": {"type": "object"}},
            "required": ["transaction"],
        },
    ),
]


@server.list_tools()
async def list_tools() -> list[Tool]:
    return TOOL_SCHEMAS


@server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    payload = _dispatch_tool(name, arguments)
    return [TextContent(type="text", text=json.dumps(payload))]


def _dispatch_tool(name: str, arguments: dict):
    if name == "get_actor_access":
        return local_get_actor_access(arguments["actor_user_id"])
    if name == "generate_access_scoped_sql":
        return local_generate_access_scoped_sql(
            arguments["question"],
            arguments["actor_user_id"],
        )
    if name == "run_access_scoped_query":
        return local_run_access_scoped_query(arguments["sql"])
    if name == "get_static_transaction":
        return local_get_static_transaction(arguments["transaction_id"])
    if name == "review_transaction_risk":
        return local_review_transaction_risk(arguments["transaction"])
    raise ValueError(f"Unknown MCP tool: {name}")


async def run_stdio_server() -> None:
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


if __name__ == "__main__":
    import anyio

    anyio.run(run_stdio_server)
