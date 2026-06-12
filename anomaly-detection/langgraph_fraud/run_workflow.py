from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from langgraph_fraud.graph import build_fraud_graph
except ImportError as exc:
    build_fraud_graph = None
    _IMPORT_ERROR = exc
else:
    _IMPORT_ERROR = None


from langgraph_fraud.tool_gateway import tool_transport


def run_langgraph_fraud_workflow(
    actor_user_id: str,
    question: str,
    use_mcp: bool = False,
) -> dict:
    if build_fraud_graph is None:
        raise ImportError(
            "LangGraph is not installed. Run: pip install -r requirements.txt"
        ) from _IMPORT_ERROR

    graph = build_fraud_graph()
    with tool_transport(use_mcp):
        result = graph.invoke({
            "actor_user_id": actor_user_id,
            "question": question,
            "framework": "langgraph+mcp" if use_mcp else "langgraph",
            "tool_transport": "mcp" if use_mcp else "local",
            "nodes_run": [],
            "tools_called": [],
            "risk_reviews": [],
            "rows": [],
        })
    result["agents_called"] = result.get("nodes_run", [])
    return result


if __name__ == "__main__":
    output = run_langgraph_fraud_workflow(
        actor_user_id="user_101",
        question="What is the recent transaction of user user_024?",
        use_mcp=True,
    )
    print(output)
