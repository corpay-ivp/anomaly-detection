# LangGraph Fraud Agents

Persona-aware fraud exploration backend built with LangGraph, FastAPI, and optional MCP-backed tool calls.

The workflow loads an actor persona, enforces user-level access, routes the question, generates scoped read-only SQL, queries local fraud data, optionally runs a rule-based risk review, and returns a concise answer.

## Project Structure

- `main.py` - FastAPI development entry point.
- `langgraph_fraud/api.py` - HTTP API models and routes.
- `langgraph_fraud/graph.py` - LangGraph workflow wiring.
- `langgraph_fraud/agents/` - explicit agent/node implementations.
- `langgraph_fraud/tools.py` - local fraud data, SQL, and risk helper tools.
- `langgraph_fraud/tool_gateway.py` - switches tool calls between local Python functions and MCP.
- `langgraph_fraud/mcp_server.py` - MCP server exposing the fraud tools.
- `langgraph_fraud/run_workflow.py` - direct Python workflow runner.
- `scripts/build_static_db.py` - builds `data/fraud_static.db` from CSV files.
- `data/personas.csv` and `data/static_transactions.csv` - source data used to build the local SQLite database.
- `AGENTS.md` - quick map of the agents and their responsibilities.

## Setup

Create and activate a virtual environment:

```bash
python -m venv venv
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

If you want OpenAI-backed SQL generation, create a local `.env` file with your API key. The workflow also includes fallback SQL paths when OpenAI is not configured.

## Build The Local Database

The SQLite database is generated from the CSV files:

```bash
python scripts/build_static_db.py
```

If `data/fraud_static.db` is missing, the application builds it automatically on first database access.

## Run The API

Start the FastAPI app:

```bash
python main.py
```

Open the interactive API docs:

```text
http://127.0.0.1:8001/docs
```

Health check:

```bash
curl http://127.0.0.1:8001/health
```

Run the workflow endpoint:

```bash
curl -X POST http://127.0.0.1:8001/workflow/run \
  -H "Content-Type: application/json" \
  -d '{
    "actor_user_id": "user_101",
    "question": "What is the recent transaction of user user_024?",
    "use_mcp": false
  }'
```

## Run The Workflow Directly

```bash
python langgraph_fraud/run_workflow.py
```

Or call it from Python:

```python
from langgraph_fraud.run_workflow import run_langgraph_fraud_workflow

result = run_langgraph_fraud_workflow(
    actor_user_id="user_101",
    question="What is the recent transaction of user user_024?",
    use_mcp=False,
)

print(result["final_response"])
print(result["agents_called"])
print(result["tools_called"])
```

Set `use_mcp=True` to route the same tool calls through the MCP client/server boundary.

## Workflow

```text
Persona Agent
  -> Access Guardrail Agent
      -> END if access denied
      -> Router Agent
          -> NL SQL Agent
              -> Data Query Agent
                  -> Risk Review Agent if route == risk_review
                  -> Response Agent otherwise
```

Each agent receives the shared `FraudWorkflowState`, adds its result, and returns the updated state.
# anomaly-detection
