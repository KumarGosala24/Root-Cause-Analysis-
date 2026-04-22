from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from db.database import get_db
from models.models import MetricsSnapshot
from models.schemas import MetricsCreate, MetricsOut

router = APIRouter()

@router.post("", response_model=MetricsOut, status_code=201)
async def ingest_metrics(
    payload: MetricsCreate, 
    db: AsyncSession = Depends(get_db)
):
    """
    Ingest new system metrics snapshot.
    Path: POST /api/metrics
    """
    snap = MetricsSnapshot(**payload.model_dump())
    db.add(snap)
    await db.commit()
    await db.refresh(snap)
    return snap


@router.get("", response_model=List[MetricsOut])
async def get_metrics(
    service: Optional[str] = None,
    limit: int = Query(100, le=500),
    db: AsyncSession = Depends(get_db),
):
    """
    Retrieve metrics history. 
    Path: GET /api/metrics
    """
    query = select(MetricsSnapshot).order_by(MetricsSnapshot.recorded_at.desc()).limit(limit)
    
    if service:
        query = query.where(MetricsSnapshot.service == service)
        
    result = await db.execute(query)
    return result.scalars().all()