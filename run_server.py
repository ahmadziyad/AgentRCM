from compliance_agent.mcp.server import mcp, initialize_services
import logging

# Configure logging to see output
logging.basicConfig(level=logging.INFO)

if __name__ == "__main__":
    print("Initializing services...")
    initialize_services()
    print("Starting server with SSE transport...")
    # Try to run with SSE transport which usually enables HTTP
    try:
        mcp.run(transport="sse")
    except TypeError:
        # Fallback if transport argument is not supported
        print("Transport argument not supported, running default...")
        mcp.run()
