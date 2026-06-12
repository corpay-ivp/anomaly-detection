import asyncio
import json
from typing import Any

import anyio
from mcp import ClientSession

from langgraph_fraud.mcp_server import server


def call_mcp_tool(name: str, arguments: dict[str, Any]) -> Any:
    """Call one fraud MCP tool through an in-process MCP client/server session."""
    return asyncio.run(_call_mcp_tool(name, arguments))


async def _call_mcp_tool(name: str, arguments: dict[str, Any]) -> Any:
    client_to_server_send, client_to_server_recv = anyio.create_memory_object_stream(0)
    server_to_client_send, server_to_client_recv = anyio.create_memory_object_stream(0)

    async with anyio.create_task_group() as task_group:
        task_group.start_soon(
            server.run,
            client_to_server_recv,
            server_to_client_send,
            server.create_initialization_options(),
        )
        async with ClientSession(server_to_client_recv, client_to_server_send) as session:
            await session.initialize()
            result = await session.call_tool(name, arguments)
            if result.isError:
                message = _extract_error_text(result.content)
                raise RuntimeError(f"MCP tool '{name}' failed: {message}")
            payload = _extract_payload(result)
        task_group.cancel_scope.cancel()
        return payload


def _extract_payload(result) -> Any:
    if result.structuredContent is not None:
        if "result" in result.structuredContent:
            return result.structuredContent["result"]
        return result.structuredContent

    if not result.content:
        return None

    first = result.content[0]
    text = getattr(first, "text", None)
    if text is None:
        return first

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text


def _extract_error_text(content: list[Any]) -> str:
    if not content:
        return "unknown error"
    return " ".join(str(getattr(item, "text", item)) for item in content)
