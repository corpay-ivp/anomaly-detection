import uvicorn

from langgraph_fraud.api import app


if __name__ == "__main__":
    print("Open API docs: http://127.0.0.1:8001/docs")
    uvicorn.run(
        "main:app",
        host="127.0.0.1",
        port=8001,
        reload=True,
    )
