from datetime import datetime
from sqlalchemy import (
    Column, String, Text, DateTime, Integer, Float,
    Enum, ForeignKey, JSON, Boolean
)
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
import uuid
import enum

from db.database import Base


class SeverityLevel(str, enum.Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class IncidentStatus(str, enum.Enum):
    OPEN = "open"
    ANALYZING = "analyzing"
    RESOLVED = "resolved"
    CLOSED = "closed"


class Incident(Base):
    __tablename__ = "incidents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    severity = Column(Enum(SeverityLevel), default=SeverityLevel.MEDIUM)
    status = Column(Enum(IncidentStatus), default=IncidentStatus.OPEN)
    service = Column(String(100), nullable=False)
    environment = Column(String(50), default="production")
    error_logs = Column(Text, nullable=True)
    stack_trace = Column(Text, nullable=True)
    metrics_snapshot = Column(JSON, nullable=True)  # {cpu, ram, disk, latency, error_rate}
    alert_source = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)
    mttr_minutes = Column(Float, nullable=True)  # Mean Time To Repair

    # Relationship to RCA analysis
    analyses = relationship("RCAAnalysis", back_populates="incident", cascade="all, delete-orphan")


class RCAAnalysis(Base):
    __tablename__ = "rca_analyses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    incident_id = Column(UUID(as_uuid=True), ForeignKey("incidents.id", ondelete="CASCADE"))
    root_cause = Column(Text, nullable=False)
    contributing_factors = Column(JSON, nullable=True)   # list of strings
    immediate_actions = Column(JSON, nullable=True)       # list of steps
    long_term_fixes = Column(JSON, nullable=True)         # list of recommendations
    affected_components = Column(JSON, nullable=True)     # list of service names
    confidence_score = Column(Float, nullable=True)       # 0.0 - 1.0
    model_used = Column(String(50), default="gpt-4o")
    tokens_used = Column(Integer, nullable=True)
    analysis_duration_ms = Column(Integer, nullable=True)
    is_human_verified = Column(Boolean, default=False)
    raw_ai_response = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    incident = relationship("Incident", back_populates="analyses")


class MetricsSnapshot(Base):
    __tablename__ = "metrics_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    service = Column(String(100), nullable=False)
    cpu_percent = Column(Float)
    memory_percent = Column(Float)
    disk_percent = Column(Float)
    error_rate = Column(Float)      # errors per second
    latency_p95_ms = Column(Float)  # 95th percentile latency
    request_rate = Column(Float)    # requests per second
    recorded_at = Column(DateTime, default=datetime.utcnow)
