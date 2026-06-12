# LangGraph Fraud Workflow

This is a LangGraph implementation of the persona-aware fraud exploration use case.

The stack is intentionally LangGraph-only:

- `langgraph_fraud/graph.py`: defines graph nodes, edges, and conditional routing.
- `langgraph_fraud/nodes.py`: node functions that update shared graph state.
- `langgraph_fraud/tools.py`: plain Python fraud tools used by the graph nodes.

## Flow

```text
User input
  |
  v
load_actor_access
  - loads persona and accessible user ids
  |
  v
access_guardrail
  - blocks questions that mention inaccessible user ids
  |
  |-- access denied --> END
  |
  v
route_question
  - decides persona_lookup, transaction_lookup, summary_query, risk_review, or general_data_query
  |
  v
generate_sql
  - generates access-scoped SQL using OpenAI when available, fallback SQL otherwise
  |
  v
query_data
  - validates and runs the SELECT query
  |
  |-- risk_review route --> risk_review
  |                         - applies rule-based transaction risk review
  |
  v
final_response
  - creates a concise answer for the user
```

## Files

- `langgraph_fraud/agents/`: separate agent implementations used as graph nodes.
- `langgraph_fraud/state.py`: shared graph state shape.
- `langgraph_fraud/nodes.py`: compatibility exports for the agent node functions.
- `langgraph_fraud/graph.py`: LangGraph nodes and edges.
- `langgraph_fraud/run_workflow.py`: runnable entry point.
- `langgraph_fraud/tools.py`: fraud data, SQL, and risk helper functions.
- `langgraph_fraud/mcp_server.py`: optional MCP server that exposes fraud tools.
- `langgraph_fraud/mcp_client.py`: optional MCP client used by the tool gateway.
- `langgraph_fraud/tool_gateway.py`: switches tool calls between local and MCP mode.
- `AGENTS.md`: quick map of agents and their responsibilities.

## Example

```bash
python langgraph_fraud/run_workflow.py
```

Or call it from Python:

```python
from langgraph_fraud.run_workflow import run_langgraph_fraud_workflow

result = run_langgraph_fraud_workflow(
    actor_user_id="user_101",
    question="What is the recent transaction of user user_024?",
)

print(result["final_response"])
print(result["nodes_run"])
print(result["tools_called"])
```

To run the same graph through MCP-backed tool calls:

```python
result = run_langgraph_fraud_workflow(
    actor_user_id="user_101",
    question="What is the recent transaction of user user_024?",
    use_mcp=True,
)
```

In local development, MCP mode uses an in-process MCP client/server session so
you can learn the protocol boundary without managing a separate process.

## Why This Is Useful

LangGraph makes the backend flow more inspectable because every step updates a central state object.
That means you can clearly see:

- which nodes ran,
- which tools/functions were called,
- where access was denied,
- which route was chosen,
- whether risk review was triggered.
