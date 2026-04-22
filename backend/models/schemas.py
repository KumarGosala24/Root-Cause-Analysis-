from datetime import datetime
from typing import Optional, List, Any
from pydantic import BaseModel, UUID4, Field
from models.models import SeverityLevel, IncidentStatus


# ── Incident Schemas ──────────────────────────────────────────────────────────

class MetricsSnapshotSchema(BaseModel):
    cpu_percent: Optional[float] = None
    memory_percent: Optional[float] = None
    disk_percent: Optional[float] = None
    error_rate: Optional[float] = None
    latency_p95_ms: Optional[float] = None
    request_rate: Optional[float] = None


class IncidentCreate(BaseModel):
    title: str = Field(..., min_length=5, max_length=255)
    description: Optional[str] = None
    severity: SeverityLevel = SeverityLevel.MEDIUM
    service: str = Field(..., min_length=1, max_length=100)
    environment: str = "production"
    error_logs: Optional[str] = None
    stack_trace: Optional[str] = None
    metrics_snapshot: Optional[MetricsSnapshotSchema] = None
    alert_source: Optional[str] = None
    auto_analyze: bool = True  # Trigger GPT-4o analysis immediately


class IncidentUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    severity: Optional[SeverityLevel] = None
    status: Optional[IncidentStatus] = None
    resolved_at: Optional[datetime] = None


class RCAAnalysisOut(BaseModel):
    id: UUID4
    root_cause: str
    contributing_factors: Optional[List[str]] = []
    immediate_actions: Optional[List[str]] = []
    long_term_fixes: Optional[List[str]] = []
    affected_components: Optional[List[str]] = []
    confidence_score: Optional[float] = None
    model_used: str
    tokens_used: Optional[int] = None
    analysis_duration_ms: Optional[int] = None
    is_human_verified: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class IncidentOut(BaseModel):
    id: UUID4
    title: str
    description: Optional[str]
    severity: SeverityLevel
    status: IncidentStatus
    service: str
    environment: str
    alert_source: Optional[str]
    metrics_snapshot: Optional[Any]
    mttr_minutes: Optional[float]
    created_at: datetime
    resolved_at: Optional[datetime]
    analyses: List[RCAAnalysisOut] = []

    model_config = {"from_attributes": True}


# ── Analysis Request ──────────────────────────────────────────────────────────

class AnalysisRequest(BaseModel):
    incident_id: UUID4


class ManualAnalysisRequest(BaseModel):
    """For ad-hoc RCA without an incident record."""
    error_logs: str
    stack_trace: Optional[str] = None
    service: str = "unknown"
    metrics: Optional[MetricsSnapshotSchema] = None


# ── Metrics ───────────────────────────────────────────────────────────────────

class MetricsCreate(BaseModel):
    service: str
    cpu_percent: Optional[float] = None
    memory_percent: Optional[float] = None
    disk_percent: Optional[float] = None
    error_rate: Optional[float] = None
    latency_p95_ms: Optional[float] = None
    request_rate: Optional[float] = None


class MetricsOut(MetricsCreate):
    id: UUID4
    recorded_at: datetime

    model_config = {"from_attributes": True}


# ── Dashboard stats ───────────────────────────────────────────────────────────

class DashboardStats(BaseModel):
    total_incidents: int
    open_incidents: int
    avg_mttr_minutes: Optional[float]
    incidents_by_severity: dict
    incidents_by_service: dict
    recent_incidents: List[IncidentOut]
