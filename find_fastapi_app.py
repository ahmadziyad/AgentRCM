from compliance_agent.mcp.server import mcp, initialize_services
from fastapi import FastAPI
import uvicorn

print("Initializing services...")
initialize_services()

print("Searching for FastAPI app in mcp object...")
found_app = None
for attr_name in dir(mcp):
    try:
        attr = getattr(mcp, attr_name)
        if isinstance(attr, FastAPI):
            print(f"Found FastAPI app at: {attr_name}")
            found_app = attr
            break
    except:
        pass

if found_app:
    print("Starting FastAPI app on port 8000...")
    uvicorn.run(found_app, host="0.0.0.0", port=8000)
else:
    print("No FastAPI app found in mcp object.")
    # Check if there is a method to create it
    if hasattr(mcp, "fastapi"):
        print("Found 'fastapi' method/attribute, checking it...")
        val = mcp.fastapi
        if callable(val):
            print("It is callable, calling it...")
            try:
                app = val()
                if isinstance(app, FastAPI):
                    print("Got FastAPI app from mcp.fastapi()")
                    uvicorn.run(app, host="0.0.0.0", port=8000)
            except Exception as e:
                print(f"Error calling mcp.fastapi(): {e}")
