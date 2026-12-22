from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class EvidenceRecord(BaseModel):
    source: str
    type: str
    timestamp: datetime | None = None
    data: dict[str, object] = Field(default_factory=dict)


class EndpointAsset(BaseModel):
    id: str
    name: str | None = None
    user: str | None = None
    tags: dict[str, str] = Field(default_factory=dict)


class EndpointAlert(BaseModel):
    alert_id: str
    source: str
    received_at: datetime
    title: str
    description: str
    severity: Literal["informational", "low", "medium", "high", "critical"]
    endpoint: EndpointAsset
    evidence: list[EvidenceRecord] = Field(default_factory=list)


class Finding(BaseModel):
    statement: str
    evidence_references: list[str] = Field(default_factory=list)
    certainty: Literal["observed", "hypothesis", "inconclusive"]


class InvestigationResponse(BaseModel):
    status: Literal[
        "true_positive",
        "benign_positive",
        "false_positive",
        "inconclusive",
    ]
    summary: str
    findings: list[Finding] = Field(default_factory=list)
    recommended_actions: list[str] = Field(default_factory=list)
    evidence_gaps: list[str] = Field(default_factory=list)
    citations: list[str] = Field(default_factory=list)


class RetrievedChunk(BaseModel):
    id: str
    document: str
    section: str
    text: str
    score: float


class KnowledgeSearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=500)
    top_k: int = Field(default=5, ge=1, le=10)


class KnowledgeSearchResponse(BaseModel):
    query: str
    results: list[RetrievedChunk] = Field(default_factory=list)

