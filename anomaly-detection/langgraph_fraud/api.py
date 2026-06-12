from typing import Any

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field

from langgraph_fraud.run_workflow import run_langgraph_fraud_workflow


app = FastAPI(
    title="LangGraph Fraud API",
    description="HTTP API for the persona-aware LangGraph fraud workflow.",
    version="0.1.0",
)


class HealthResponse(BaseModel):
    status: str = "ok"
    service: str = "langgraph-fraud-api"


class FraudWorkflowRequest(BaseModel):
    actor_user_id: str = Field(
        ...,
        min_length=1,
        examples=["user_101"],
        description="Persona user id for access-scoped fraud analysis.",
    )
    question: str = Field(
        ...,
        min_length=1,
        examples=["What is the recent transaction of user user_024?"],
        description="Natural-language fraud or transaction question.",
    )
    use_mcp: bool = Field(
        default=False,
        description="Route fraud tool calls through the MCP client/server boundary.",
    )


class FraudWorkflowResponse(BaseModel):
    model_config = ConfigDict(extra="allow")

    actor_user_id: str
    question: str
    final_response: str | None = None
    access_denied: bool = False
    denied_user_ids: list[str] = Field(default_factory=list)
    route: str | None = None
    route_reason: str | None = None
    generated_sql: str | None = None
    rows: list[dict[str, Any]] = Field(default_factory=list)
    risk_reviews: list[dict[str, Any]] = Field(default_factory=list)
    agents_called: list[str] = Field(default_factory=list)
    tools_called: list[str] = Field(default_factory=list)
    framework: str | None = None
    tool_transport: str | None = None


@app.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse()


@app.post(
    "/workflow/run",
    response_model=FraudWorkflowResponse,
    status_code=status.HTTP_200_OK,
)
def run_workflow(request: FraudWorkflowRequest) -> dict[str, Any]:
    try:
        return run_langgraph_fraud_workflow(
            actor_user_id=request.actor_user_id,
            question=request.question,
            use_mcp=request.use_mcp,
        )
    except ImportError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Workflow execution failed: {exc}",
        ) from exc
