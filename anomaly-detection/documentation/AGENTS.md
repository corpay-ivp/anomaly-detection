# LangGraph Fraud Agents

This backend uses LangGraph nodes as explicit agents. Each agent receives the
shared `FraudWorkflowState`, adds its result, and returns the updated state.

## Agents

| Agent | File | Graph node | Responsibility |
| --- | --- | --- | --- |
| Persona Agent | `langgraph_fraud/agents/persona_agent.py` | `load_actor_access` | Loads the actor persona and user ids the actor may access. |
| Access Guardrail Agent | `langgraph_fraud/agents/access_guardrail_agent.py` | `access_guardrail` | Blocks questions that mention inaccessible user ids. |
| Router Agent | `langgraph_fraud/agents/router_agent.py` | `route_question` | Classifies the question into lookup, summary, risk review, persona lookup, or general data query. |
| NL SQL Agent | `langgraph_fraud/agents/nl_sql_agent.py` | `generate_sql` | Generates SQL scoped to the actor's allowed users. |
| Data Query Agent | `langgraph_fraud/agents/data_query_agent.py` | `query_data` | Validates and runs the generated read-only SQL. |
| Risk Review Agent | `langgraph_fraud/agents/risk_review_agent.py` | `risk_review` | Reviews transaction rows using rule-based risk signals. |
| Response Agent | `langgraph_fraud/agents/response_agent.py` | `final_response` | Produces the final user-facing answer. |

## Flow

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

`langgraph_fraud/nodes.py` re-exports the agent functions so
`langgraph_fraud/graph.py` can stay focused on graph wiring.

## MCP Integration

The agents call fraud tools through `langgraph_fraud/tool_gateway.py`.
By default, the gateway calls local Python functions in `langgraph_fraud/tools.py`.
When `run_langgraph_fraud_workflow(..., use_mcp=True)` is used, the same gateway
calls tools through an MCP client/server session backed by `langgraph_fraud/mcp_server.py`.

```text
Agent
  -> tool_gateway
      -> local tools.py function, or
      -> MCP client -> MCP server -> tools.py function
```

This keeps LangGraph responsible for orchestration while MCP becomes the tool
protocol boundary.
