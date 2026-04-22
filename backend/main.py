import os
import random
import asyncio
import traceback
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# --- ENVIRONMENT LOADING ---
env_path = Path(__file__).resolve().parent.parent / '.env'
load_dotenv(dotenv_path=env_path)

from db.database import engine, Base, AsyncSessionLocal
from routers import incidents, analysis, metrics, health

# FIXED IMPORT: We import Incident directly from your routers folder
from routers.incidents import Incident  

# --- PRO FEATURE: LIVE LOG GENERATOR CONFIG ---
SIMULATION_ACTIVE = True 

COMMON_LOGS = [
    "INFO: User {id} authenticated successfully",
    "DEBUG: Query executed on primary_db in {ms}ms",
    "INFO: GET /api/v1/incidents - 200 OK",
    "WARN: High memory pressure detected in {service}",
    "DEBUG: Cache hit for key: session_{id}",
    "INFO: Background worker heartbeat - healthy"
]

async def log_stream_simulator():
    """Simulates a constant stream of system logs in the background."""
    while True:
        await asyncio.sleep(2)

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    asyncio.create_task(log_stream_simulator())
    yield

app = FastAPI(
    title="AI-Driven RCA Command Center",
    description="Principal SRE Dashboard with Automated AI Diagnosis",
    version="2.0.0",
    lifespan=lifespan,
    redirect_slashes=False
)

# --- NEW: LOG AGGREGATOR MIDDLEWARE (The Automatic Part) ---
@app.middleware("http")
async def log_aggregator_middleware(request: Request, call_next):
    try:
        return await call_next(request)
    except Exception as e:
        error_trace = traceback.format_exc()
        error_type = type(e).__name__
        
        # --- ASYNC AGGREGATOR LOGIC ---
        async with AsyncSessionLocal() as db:
            try:
                # FIXED: Changed from 'models.incident.Incident' to just 'Incident'
                auto_incident = Incident(
                    title=f"AUTO-DETECT: {error_type} in {request.url.path}",
                    service="System-Aggregator",
                    severity="critical",
                    status="open",
                    error_logs=error_trace,
                    description=f"Automated capture of {error_type} triggered during {request.method} request."
                )
                db.add(auto_incident)
                await db.commit() 
                print(f"🚨 AGGREGATOR: Automatically logged {error_type} to database.")
            except Exception as db_err:
                print(f"❌ AGGREGATOR ERROR: Could not save to DB: {db_err}")
            finally:
                await db.close() 
            
        raise e

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- NEW: TEST CRASH ROUTE (For your Demo) ---
@app.get("/api/test-crash")
async def test_crash():
    """Call this route to prove the Automatic Aggregator works!"""
    return 1 / 0 # This will cause a ZeroDivisionError

# --- SIMULATION CONTROL ENDPOINTS ---
@app.get("/api/toggle-sim")
async def toggle_simulation():
    global SIMULATION_ACTIVE
    SIMULATION_ACTIVE = not SIMULATION_ACTIVE
    print(f"--- SIMULATION TOGGLED: {SIMULATION_ACTIVE} ---")
    return {"active": SIMULATION_ACTIVE}

@app.get("/api/system/logs")
async def get_live_logs():
    if not SIMULATION_ACTIVE:
        return []
    return [
        f"[{random.randint(10, 23)}:{random.randint(10, 59)}:01] " + 
        random.choice(COMMON_LOGS).format(
            id=random.randint(100, 999), 
            ms=random.randint(1, 100), 
            service=random.choice(["auth", "api", "db"])
        ) for _ in range(5)
    ]

# Routes
app.include_router(health.router, prefix="/api/health", tags=["Health"])
app.include_router(incidents.router, prefix="/api/incidents", tags=["Incidents"])
app.include_router(analysis.router, prefix="/api/analysis", tags=["RCA Analysis"])
app.include_router(metrics.router, prefix="/api/metrics", tags=["Metrics"])