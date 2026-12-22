from fastapi import FastAPI, HTTPException

from app.groq_client import GroqInvestigationClient, InvestigationClient
from app.rag import LocalKnowledgeRetriever
from app.schemas import (
    EndpointAlert,
    InvestigationResponse,
    KnowledgeSearchRequest,
    KnowledgeSearchResponse,
)

app = FastAPI(
    title="SOC Endpoint Agent Prototype",
    version="0.1.0",
)
knowledge_retriever = LocalKnowledgeRetriever()


def get_investigation_client() -> InvestigationClient:
    try:
        return GroqInvestigationClient()
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/knowledge/search", response_model=KnowledgeSearchResponse)
async def search_knowledge(request: KnowledgeSearchRequest) -> KnowledgeSearchResponse:
    return KnowledgeSearchResponse(
        query=request.query,
        results=knowledge_retriever.search(request.query, request.top_k),
    )


@app.post("/agents/endpoint/investigate", response_model=InvestigationResponse)
async def investigate_endpoint_alert(alert: EndpointAlert) -> InvestigationResponse:
    client = get_investigation_client()
    try:
        query = f"{alert.title}\n{alert.description}"
        retrieved_chunks = knowledge_retriever.search(query, top_k=5)
        return await client.investigate(alert, retrieved_chunks)
    except Exception as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Endpoint investigation failed: {type(exc).__name__}",
        ) from exc

