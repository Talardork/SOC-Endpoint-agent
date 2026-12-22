from datetime import datetime, timezone

from fastapi.testclient import TestClient

import app.main as main
from app.schemas import (
    EndpointAlert,
    Finding,
    InvestigationResponse,
    RetrievedChunk,
)


class StubClient:
    async def investigate(
        self,
        alert: EndpointAlert,
        retrieved_chunks: list[RetrievedChunk],
    ) -> InvestigationResponse:
        return InvestigationResponse(
            status="true_positive",
            summary=f"Assessment for {alert.alert_id}",
            findings=[
                Finding(
                    statement="Suspicious process evidence was supplied.",
                    evidence_references=["process-1"],
                    certainty="observed",
                )
            ],
            recommended_actions=["Review the process in the endpoint console."],
            evidence_gaps=[],
            citations=[],
        )


def test_health():
    client = TestClient(main.app)
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_investigate(monkeypatch):
    monkeypatch.setattr(main, "get_investigation_client", lambda: StubClient())
    payload = {
        "alert_id": "alert-001",
        "source": "mock",
        "received_at": datetime.now(timezone.utc).isoformat(),
        "title": "Suspicious PowerShell",
        "description": "Mocked endpoint alert",
        "severity": "high",
        "endpoint": {"id": "device-1", "name": "WS-1", "user": "analyst"},
        "evidence": [
            {
                "source": "mock",
                "type": "process",
                "data": {"process_id": 1234, "name": "powershell.exe"},
            }
        ],
    }

    client = TestClient(main.app)
    response = client.post("/agents/endpoint/investigate", json=payload)

    assert response.status_code == 200
    assert response.json()["status"] == "true_positive"
    assert response.json()["summary"] == "Assessment for alert-001"


def test_knowledge_search():
    client = TestClient(main.app)
    response = client.post(
        "/knowledge/search",
        json={"query": "PowerShell process ancestry command line", "top_k": 3},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["query"] == "PowerShell process ancestry command line"
    assert len(body["results"]) <= 3
    assert body["results"]
    assert "document" in body["results"][0]

