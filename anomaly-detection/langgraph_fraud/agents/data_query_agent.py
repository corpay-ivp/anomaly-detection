from langgraph_fraud.agents.state_utils import append_state_list
from langgraph_fraud.state import FraudWorkflowState
from langgraph_fraud.tool_gateway import run_access_scoped_query


def query_data(state: FraudWorkflowState) -> FraudWorkflowState:
    """Data Query Agent: validate and execute the generated read-only SQL."""
    rows = run_access_scoped_query(state["generated_sql"])
    return {
        **state,
        "rows": rows,
        "nodes_run": append_state_list(state, "nodes_run", "query_data"),
        "tools_called": append_state_list(state, "tools_called", "run_access_scoped_query"),
    }
