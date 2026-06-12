from langgraph_fraud.state import FraudWorkflowState


def append_state_list(state: FraudWorkflowState, key: str, value: str) -> list[str]:
    return [*state.get(key, []), value]

