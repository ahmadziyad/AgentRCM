from compliance_agent.mcp.server import mcp
import inspect

print("MCP Type:", type(mcp))
print("Dir MCP:", dir(mcp))

# Check for common attributes
attributes = dir(mcp)
interesting = [a for a in attributes if "app" in a or "server" in a or "run" in a or "mount" in a]
print("Interesting attributes:", interesting)

# Check if it's a FastMCP instance
from fastmcp import FastMCP
if isinstance(mcp, FastMCP):
    print("It is a FastMCP instance")
    # Check if FastMCP has a mount method or similar
    print("FastMCP dir:", dir(FastMCP))
