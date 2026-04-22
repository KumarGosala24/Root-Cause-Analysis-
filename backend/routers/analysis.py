from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from db.database import get_db
from models.models import Incident, RCAAnalysis
from models.schemas import AnalysisRequest, ManualAnalysisRequest, RCAAnalysisOut
from services.gpt_rca import analyze_incident

router = APIRouter()


# ... keep existing imports

@router.get("") # Add this to handle the 404 on GET /api/analysis
async def list_analyses(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(RCAAnalysis))
    return result.scalars().all()

# ... keep @router.post("/trigger") and others


@router.post("/trigger", response_model=RCAAnalysisOut)
async def trigger_rca(payload: AnalysisRequest, db: AsyncSession = Depends(get_db)):
    """Synchronously trigger GPT-4o RCA for an existing incident."""
    result = await db.execute(
        select(Incident).where(Incident.id == payload.incident_id)
    )
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    metrics = incident.metrics_snapshot or {}
    analysis = await analyze_incident(
        service=incident.service,
        error_logs=incident.error_logs or incident.description or "",
        stack_trace=incident.stack_trace,
        metrics=metrics,
    )

    rca = RCAAnalysis(
        incident_id=incident.id,
        root_cause=analysis.get("root_cause", "Unknown"),
        contributing_factors=analysis.get("contributing_factors", []),
        immediate_actions=analysis.get("immediate_actions", []),
        long_term_fixes=analysis.get("long_term_fixes", []),
        affected_components=analysis.get("affected_components", []),
        confidence_score=analysis.get("confidence_score"),
        tokens_used=analysis.get("tokens_used"),
        analysis_duration_ms=analysis.get("duration_ms"),
        raw_ai_response=analysis.get("raw_response"),
    )
    db.add(rca)
    await db.commit()
    await db.refresh(rca)
    return rca


@router.post("/manual", response_model=dict)
async def manual_analysis(payload: ManualAnalysisRequest):
    """
    Ad-hoc RCA from raw logs — no incident record needed.
    Useful for pasting logs directly and getting instant analysis.
    """
    metrics = payload.metrics.model_dump() if payload.metrics else None
    analysis = await analyze_incident(
        service=payload.service,
        error_logs=payload.error_logs,
        stack_trace=payload.stack_trace,
        metrics=metrics,
    )
    # Remove internal fields before returning
    analysis.pop("raw_response", None)
    return analysis


@router.get("/{analysis_id}", response_model=RCAAnalysisOut)
async def get_analysis(analysis_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(RCAAnalysis).where(RCAAnalysis.id == analysis_id))
    rca = result.scalar_one_or_none()
    if not rca:
        raise HTTPException(status_code=404, detail="Analysis not found")
    return rca


@router.patch("/{analysis_id}/verify", response_model=RCAAnalysisOut)
async def verify_analysis(analysis_id: UUID, db: AsyncSession = Depends(get_db)):
    """Mark an AI analysis as human-verified."""
    result = await db.execute(select(RCAAnalysis).where(RCAAnalysis.id == analysis_id))
    rca = result.scalar_one_or_none()
    if not rca:
        raise HTTPException(status_code=404, detail="Analysis not found")
    rca.is_human_verified = True
    await db.commit()
    await db.refresh(rca)
    return rca
