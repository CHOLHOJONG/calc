import os
from typing import Any, Dict
from fastapi import Body, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.mcp_server import MCPHandler
from app.routes.calc_routes import router as calc_router

app = FastAPI(
    title="Toddler/Kids Smart Calculator API & Mock MCP Service",
    description=(
        "OpenAPI 3.0 compliant FastAPI backend and Model Context Protocol (MCP) tool server "
        "providing four basic arithmetic operations (+, -, *, /) for toddlers, calculation history tracking, "
        "parental deletion gates, creator & IT Admin isolation, and sub-3-second latency."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
    openapi_tags=[
        {
            "name": "Calculator & History",
            "description": "Core arithmetic operations and calculation history management endpoints."
        },
        {
            "name": "Model Context Protocol (MCP)",
            "description": "Standardized MCP endpoints for AI agent and tool integration."
        },
        {
            "name": "System",
            "description": "System health and diagnostic probes."
        }
    ]
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(calc_router)


# MCP JSON-RPC / REST endpoints
@app.get("/api/v1/mcp/tools", tags=["Model Context Protocol (MCP)"], summary="List available MCP tools")
async def list_mcp_tools():
    """Returns the list of tools and schemas available for Model Context Protocol agents."""
    return {"tools": MCPHandler.list_tools()}


@app.post("/api/v1/mcp/call", tags=["Model Context Protocol (MCP)"], summary="Invoke an MCP tool")
async def call_mcp_tool(payload: Dict[str, Any] = Body(...)):
    """Executes a tool call using MCP arguments and returns the tool output."""
    name = payload.get("name")
    arguments = payload.get("arguments", {})
    if not name:
        raise HTTPException(status_code=400, detail="Missing tool 'name' parameter in payload.")

    result = MCPHandler.call_tool(name=name, arguments=arguments)
    return result


# Mount static assets
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")


@app.get("/", include_in_schema=False)
async def serve_index():
    index_file = os.path.join(static_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "Kids Calculator API is running. Visit /docs for OpenAPI documentation."}
