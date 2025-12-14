import asyncio
import logging
from typing import Optional, List
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn

# Import from the existing codebase
from compliance_agent.mcp.server import (
    initialize_services,
    query_compliance as mcp_query_compliance,
    get_recent_alerts as mcp_get_recent_alerts,
    search_documents as mcp_search_documents,
    analyze_policy as mcp_analyze_policy
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("swagger_wrapper")

# Create FastAPI app
app = FastAPI(
    title="Compliance Monitoring Agent API",
    description="Swagger UI wrapper for Compliance Monitoring Agent MCP tools",
    version="0.1.0"
)

# Request Models
class QueryRequest(BaseModel):
    question: str
    max_sources: int = 5

class AlertsRequest(BaseModel):
    limit: int = 10
    severity: Optional[str] = None

class SearchRequest(BaseModel):
    query: str
    source: Optional[str] = None
    top_k: int = 5

class AnalyzeRequest(BaseModel):
    policy_text: str
    max_sources: int = 10

# Startup event
@app.on_event("startup")
async def startup_event():
    logger.info("Initializing services...")
    initialize_services()
    logger.info("Services initialized.")

# Endpoints
@app.post("/query_compliance", summary="Query Compliance System")
async def query_compliance(request: QueryRequest):
    """Query the compliance system about regulatory topics."""
    try:
        return await mcp_query_compliance(request.question, request.max_sources)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/get_recent_alerts", summary="Get Recent Alerts")
async def get_recent_alerts(request: AlertsRequest):
    """Get recent compliance alerts."""
    try:
        return await mcp_get_recent_alerts(request.limit, request.severity)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search_documents", summary="Search Documents")
async def search_documents(request: SearchRequest):
    """Search for specific regulatory documents."""
    try:
        return await mcp_search_documents(request.query, request.source, request.top_k)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze_policy", summary="Analyze Policy")
async def analyze_policy(request: AnalyzeRequest):
    """Analyze a policy against current regulations."""
    try:
        return await mcp_analyze_policy(request.policy_text, request.max_sources)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
