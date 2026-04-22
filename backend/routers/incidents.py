import asyncio
from datetime import datetime
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from sqlalchemy.orm import selectinload

from db.database import get_db
from models.models import Incident, RCAAnalysis, SeverityLevel, IncidentStatus
from models.schemas import IncidentCreate, IncidentUpdate, IncidentOut, DashboardStats
from services.gpt_rca import analyze_incident

router = APIRouter()

# ─── BACKGROUND TASKS ────────────────────────────────────────────────────────

async def _run_rca_background(incident_id: UUID, db: AsyncSession):
    """Background task: fetch incident, call GPT-4o, save RCA result."""
    try:
        result = await db.execute(select(Incident).where(Incident.id == incident_id))
        incident = result.scalar_one_or_none()
        if not incident:
            return

        # Mark as analyzing
        await db.execute(
            update(Incident).where(Incident.id == incident_id)
            .values(status=IncidentStatus.ANALYZING)
        )
        await db.commit()

        metrics = incident.metrics_snapshot or {}
        analysis = await analyze_incident(
            service=incident.service,
            error_logs=incident.error_logs or incident.description or "",
            stack_trace=incident.stack_trace,
            metrics=metrics,
        )

        rca = RCAAnalysis(
            incident_id=incident_id,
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

        # Update incident status back to open
        await db.execute(
            update(Incident).where(Incident.id == incident_id)
            .values(status=IncidentStatus.OPEN)
        )
        await db.commit()

    except Exception as e:
        print(f"[RCA Background Task Error] incident={incident_id}: {e}")

# ─── REMEDIATION ENDPOINT ────────────────────────────────────────────────────

@router.post("/{incident_id}/remediate")
async def remediate_incident(
    incident_id: UUID, 
    payload: dict, 
    db: AsyncSession = Depends(get_db)
):
    """Execute a technical remediation action."""
    result = await db.execute(select(Incident).where(Incident.id == incident_id))
    incident = result.scalar_one_or_none()
    
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    action = payload.get("action", "Unknown Action")
    await asyncio.sleep(2) # Simulate processing
    
    print(f"🛠️ [REMEDIATION EXECUTED] Incident: {incident_id} | Action: {action}")
    
    return {
        "status": "success",
        "message": f"Successfully executed: {action}",
        "execution_time": "2.0s",
        "timestamp": datetime.utcnow()
    }

# ─── STANDARD CRUD ROUTES ───────────────────────────────────────────────────

# Changed "/" to "" to match /api/incidents exactly
@router.post("", response_model=IncidentOut, status_code=201)
async def create_incident(
    payload: IncidentCreate,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    metrics = payload.metrics_snapshot.model_dump() if payload.metrics_snapshot else None
    incident = Incident(
        title=payload.title,
        description=payload.description,
        severity=payload.severity,
        service=payload.service,
        environment=payload.environment,
        error_logs=payload.error_logs,
        stack_trace=payload.stack_trace,
        metrics_snapshot=metrics,
        alert_source=payload.alert_source,
    )
    db.add(incident)
    await db.commit()
    await db.refresh(incident)

    if payload.auto_analyze:
        background_tasks.add_task(_run_rca_background, incident.id, db)

    result = await db.execute(
        select(Incident)
        .options(selectinload(Incident.analyses))
        .where(Incident.id == incident.id)
    )
    return result.scalar_one()

# Changed "/" to "" to match /api/incidents exactly
@router.get("", response_model=List[IncidentOut])
async def list_incidents(
    severity: Optional[SeverityLevel] = None,
    status: Optional[IncidentStatus] = None,
    service: Optional[str] = None,
    limit: int = Query(50, le=200),
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
):
    query = select(Incident).options(selectinload(Incident.analyses))

    if severity:
        query = query.where(Incident.severity == severity)
    if status:
        query = query.where(Incident.status == status)
    if service:
        query = query.where(Incident.service.ilike(f"%{service}%"))

    query = query.order_by(Incident.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    return result.scalars().all()

@router.get("/dashboard", response_model=DashboardStats)
async def dashboard_stats(db: AsyncSession = Depends(get_db)):
    total = await db.scalar(select(func.count()).select_from(Incident))
    open_count = await db.scalar(
        select(func.count()).select_from(Incident)
        .where(Incident.status == IncidentStatus.OPEN)
    )
    avg_mttr = await db.scalar(
        select(func.avg(Incident.mttr_minutes))
        .where(Incident.mttr_minutes.isnot(None))
    )

    sev_rows = await db.execute(select(Incident.severity, func.count()).group_by(Incident.severity))
    by_severity = {row[0]: row[1] for row in sev_rows}

    svc_rows = await db.execute(select(Incident.service, func.count()).group_by(Incident.service))
    by_service = {row[0]: row[1] for row in svc_rows}

    recent_result = await db.execute(
        select(Incident)
        .options(selectinload(Incident.analyses))
        .order_by(Incident.created_at.desc())
        .limit(5)
    )
    recent = recent_result.scalars().all()

    return DashboardStats(
        total_incidents=total or 0,
        open_incidents=open_count or 0,
        avg_mttr_minutes=round(avg_mttr, 1) if avg_mttr else None,
        incidents_by_severity=by_severity,
        incidents_by_service=by_service,
        recent_incidents=recent,
    )

@router.get("/{incident_id}", response_model=IncidentOut)
async def get_incident(incident_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Incident).options(selectinload(Incident.analyses)).where(Incident.id == incident_id)
    )
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    return incident

@router.patch("/{incident_id}", response_model=IncidentOut)
async def update_incident(
    incident_id: UUID,
    payload: IncidentUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Incident).where(Incident.id == incident_id))
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")

    updates = payload.model_dump(exclude_unset=True)

    if "status" in updates and updates["status"] == IncidentStatus.RESOLVED:
        if not updates.get("resolved_at"):
            updates["resolved_at"] = datetime.utcnow()
        delta = updates["resolved_at"] - incident.created_at
        updates["mttr_minutes"] = round(delta.total_seconds() / 60, 1)

    for key, val in updates.items():
        setattr(incident, key, val)

    await db.commit()
    await db.refresh(incident)

    result = await db.execute(
        select(Incident).options(selectinload(Incident.analyses)).where(incident_id == Incident.id)
    )
    return result.scalar_one()

@router.delete("/{incident_id}", status_code=204)
async def delete_incident(incident_id: UUID, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Incident).where(Incident.id == incident_id))
    incident = result.scalar_one_or_none()
    if not incident:
        raise HTTPException(status_code=404, detail="Incident not found")
    await db.delete(incident)
    await db.commit()