# import os
# import json
# import time
# import logging
# from typing import Optional
# from openai import AsyncOpenAI  # Groq uses the OpenAI-compatible client

# logger = logging.getLogger(__name__)

# # --- Groq Configuration ---
# # Get your key from https://console.groq.com/
# api_key = os.getenv("OPENAI_API_KEY") 
# # We point the client to Groq's endpoint
# client = AsyncOpenAI(
#     base_url="https://api.groq.com/openai/v1",
#     api_key=api_key
# ) if api_key else None

# # Llama 3 on Groq is perfect for JSON RCA analysis
# MODEL_NAME = "llama-3.3-70b-versatile" 

# SYSTEM_PROMPT = """You are an expert Senior Site Reliability Engineer (SRE).
# Your task is to perform a Root Cause Analysis (RCA) based on logs, stack traces, and metrics.

# CRITICAL INSTRUCTIONS:
# 1. CLASSIFY THE ERROR: Determine if the failure is APPLICATION, INFRASTRUCTURE, or NETWORK.
# 2. SOURCE CODE ANALYSIS: Identify exact file and line numbers from stack traces.
# 3. DATA-DRIVEN: Do NOT assume a "traffic spike" unless metrics show high load.

# You MUST respond with a valid JSON object including: root_cause, contributing_factors, 
# immediate_actions, long_term_fixes, affected_components, and confidence_score.
# """

# def _build_user_prompt(service: str, error_logs: str, stack_trace: Optional[str], metrics: Optional[dict]) -> str:
#     m = metrics if isinstance(metrics, dict) else {}
#     parts = [
#         f"CONTEXT:",
#         f"- Target Service: {service}",
#         f"- Error Logs: {error_logs or 'N/A'}",
#     ]
#     if stack_trace:
#         parts += [f"- Detailed Stack Trace: {stack_trace}"]
#     if m:
#         parts += [f"- Metrics Snapshot: CPU {m.get('cpu_percent')}% | RAM {m.get('memory_percent')}%"]
    
#     parts += ["\nAnalyze the data above. What is the technical root cause? Output JSON only."]
#     return "\n".join(parts)

# async def analyze_incident(service, error_logs, stack_trace=None, metrics=None):
#     """
#     Analyzes an incident using Groq (Llama 3). 
#     If USE_MOCK_AI is 'true', returns a simulated response.
#     """
    
#     # ─── SMART MOCK MODE LOGIC ───
#     if os.getenv("USE_MOCK_AI", "false").lower() == "true":
#         print(f"DEBUG: [SMART MOCK MODE] Analyzing {service}...")
#         await asyncio.sleep(1)  # Simulate thinking
        
#         logs = str(error_logs).lower()
        
#         # Application Logic Error
#         if "nonetype" in logs or "subscriptable" in logs:
#             return {
#                 "root_cause": f"Application Logic Error: A NoneType object was accessed in {service}.",
#                 "contributing_factors": ["Missing null check", "Invalid ID lookup"],
#                 "immediate_actions": ["Add null validation", "Implement 404 handling"],
#                 "long_term_fixes": ["Defensive programming", "Unit tests for empty responses"],
#                 "affected_components": [service],
#                 "confidence_score": 0.98,
#                 "model_used": "Smart Mock"
#             }
        
#         # Connection/Database Error
#         elif "connection" in logs or "db" in logs or "timeout" in logs:
#             return {
#                 "root_cause": "Database Error: Connection pool exhausted.",
#                 "contributing_factors": ["High concurrent connections"],
#                 "immediate_actions": ["Kill idle connections", "Scale pool"],
#                 "long_term_fixes": ["Implement pgbouncer", "Indexing"],
#                 "affected_components": ["PostgreSQL", service],
#                 "confidence_score": 0.85,
#                 "model_used": "Smart Mock"
#             }

#         # Fallback
#         return {
#             "root_cause": f"General anomaly in {service}.",
#             "contributing_factors": ["Unexpected input"],
#             "immediate_actions": ["Review full logs"],
#             "long_term_fixes": ["Expand logging"],
#             "affected_components": [service],
#             "confidence_score": 0.5,
#             "model_used": "Smart Mock"
#         }

#     # ─── REAL GROQ AI LOGIC ───
#     if not client:
#         return {"root_cause": "Groq Client not initialized. Check API Key.", "confidence_score": 0}

#     print(f"DEBUG: [GROQ LIVE AI] Analyzing {service} with {MODEL_NAME}...")
#     user_prompt = _build_user_prompt(service, error_logs, stack_trace, metrics)
#     start_time = time.monotonic()

#     try:
#         response = await client.chat.completions.create(
#             model=MODEL_NAME,
#             messages=[
#                 {"role": "system", "content": SYSTEM_PROMPT},
#                 {"role": "user", "content": user_prompt},
#             ],
#             temperature=0.1,
#             # Groq supports JSON mode just like OpenAI
#             response_format={"type": "json_object"}, 
#         )

#         duration_ms = int((time.monotonic() - start_time) * 1000)
#         raw = response.choices[0].message.content
#         analysis = json.loads(raw)
        
#         analysis["tokens_used"] = response.usage.total_tokens
#         analysis["duration_ms"] = duration_ms
#         analysis["raw_response"] = raw
#         analysis["model_used"] = f"Groq ({MODEL_NAME})"
#         return analysis

#     except Exception as e:
#         logger.error(f"Groq RCA Error: {e}")
#         return {
#             "root_cause": f"Failed to perform Groq analysis: {str(e)}",
#             "confidence_score": 0.0,
#             "model_used": "error"
#         }




import os
import json
import time
import logging
import asyncio
from typing import Optional, Dict, Any
from datetime import datetime
from openai import AsyncOpenAI

# Configure high-visibility logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("RCA-Engine")

# --- Provider Configuration ---
# Get Groq Key from environment: https://console.groq.com/
API_KEY = os.getenv("OPENAI_API_KEY") 
USE_MOCK = os.getenv("USE_MOCK_AI", "false").lower() == "true"

# Using Llama 3.3 70B for the best reasoning-to-speed ratio
MODEL_NAME = "llama-3.3-70b-versatile" 

# Initialize Groq Client
client = None
if API_KEY:
    client = AsyncOpenAI(
        base_url="https://api.groq.com/openai/v1",
        api_key=API_KEY
    )

# --- The "Principal SRE" System Prompt ---
SYSTEM_PROMPT = """You are a Principal Site Reliability Engineer (SRE).
Your mission is to perform a high-fidelity Root Cause Analysis (RCA).

CRITICAL INSTRUCTIONS:
1. ROOT CAUSE: Do NOT use one-word answers like 'Infrastructure'. 
   Explain the exact technical failure (e.g., 'Memory leak in Auth-Service worker threads causing K8s OOMKill').
2. SOURCE ANALYSIS: Pinpoint exact files or services from logs.
3. LOGIC: Connect metrics (CPU/RAM) to the logs provided.

You MUST return a valid JSON object. 
Fields: root_cause, contributing_factors (list), immediate_actions (list), long_term_fixes (list), affected_components (list), confidence_score (float).
"""

def _build_user_prompt(service: str, logs: str, trace: Optional[str], metrics: Optional[dict]) -> str:
    m = metrics or {}
    return f"""
[CONTEXT]
- Target Service: {service}
- Error Logs: {logs or 'N/A'}
- Stack Trace: {trace or 'N/A'}
- Metrics: CPU {m.get('cpu_percent', 'N/A')}% | RAM {m.get('memory_percent', 'N/A')}%

[TASK]
Identify the root cause. Return JSON only.
"""

async def analyze_incident(service: str, error_logs: str, stack_trace: str = None, metrics: dict = None) -> Dict[str, Any]:
    """
    Core RCA Engine. Handles Groq API calls with robust fallback logic.
    """
    if USE_MOCK:
        return await _generate_smart_mock(service, error_logs)

    if not client:
        logger.error("API Key missing. Check OPENAI_API_KEY in .env")
        return {"root_cause": "System: AI API Key not configured.", "confidence_score": 0}

    start_time = time.monotonic()
    logger.info(f"🚀 Starting Live RCA for: {service}")

    try:
        response = await client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": _build_user_prompt(service, error_logs, stack_trace, metrics)},
            ],
            temperature=0.1,
            response_format={"type": "json_object"},
        )

        duration_ms = int((time.monotonic() - start_time) * 1000)
        raw_content = response.choices[0].message.content
        
        # Log raw response to terminal for debugging
        logger.info(f"🤖 Raw AI Output: {raw_content}")
        
        analysis = json.loads(raw_content)

        # Build a safe response object (prevents 'Unknown' or crashes)
        return {
            "root_cause": analysis.get("root_cause", "Detailed analysis unavailable for this log pattern."),
            "contributing_factors": analysis.get("contributing_factors", ["Systemic observability gaps"]),
            "immediate_actions": analysis.get("immediate_actions", ["Manual log inspection required"]),
            "long_term_fixes": analysis.get("long_term_fixes", ["Enhance error handling and tracing"]),
            "affected_components": analysis.get("affected_components", [service]),
            "confidence_score": analysis.get("confidence_score", 0.5),
            "tokens_used": response.usage.total_tokens,
            "duration_ms": duration_ms,
            "model_used": f"Groq/{MODEL_NAME}",
            "processed_at": datetime.utcnow().isoformat()
        }

    except Exception as e:
        logger.error(f"❌ RCA Engine Crash: {str(e)}")
        return {
            "root_cause": f"Engine Exception: {str(e)}",
            "confidence_score": 0.0,
            "model_used": "error-fallback"
        }

async def _generate_smart_mock(service: str, error_logs: str) -> Dict[str, Any]:
    """Fallback mock logic for local testing without internet/keys."""
    await asyncio.sleep(0.5)
    logs = str(error_logs).lower()
    
    if "connection" in logs or "timeout" in logs:
        rc = "Database Connection Pool Saturation"
    elif "memory" in logs or "oom" in logs:
        rc = "Infrastructure: Out-of-Memory (OOM) Termination"
    else:
        rc = f"Application Exception in {service}"

    return {
        "root_cause": rc,
        "contributing_factors": ["High traffic volume", "Sub-optimal resource limits"],
        "immediate_actions": ["Scale service replicas", "Flush connection pools"],
        "long_term_fixes": ["Implement auto-scaling", "Memory profiling"],
        "affected_components": [service],
        "confidence_score": 0.9,
        "model_used": "Smart-Mock-v3",
        "processed_at": datetime.utcnow().isoformat()
    }