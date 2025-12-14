from compliance_agent.mcp.server import mcp
import uvicorn

print("MCP Object:", mcp)
print("Dir MCP:", dir(mcp))

# Check for FastAPI app
if hasattr(mcp, "_fastapi_app"):
    print("Found _fastapi_app")
elif hasattr(mcp, "fastapi_app"):
    print("Found fastapi_app")
else:
    print("No obvious FastAPI app found")
