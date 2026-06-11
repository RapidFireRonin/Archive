import uvicorn
from fastapi import FastAPI
from pydantic import BaseModel, Field # Use Field for better documentation
from fastapi_mcp import FastApiMCP

# --- Configuration ---
# IMPORTANT: For local testing, this is usually fine.
# For deployment, set this to the *PUBLICLY ACCESSIBLE* URL of your API.
API_BASE_URL = "http://127.0.0.1:8000"
MCP_MOUNT_PATH = "/mcp" # The path where the MCP server will be available

# --- Define Request/Response Models (using Pydantic) ---
# Using models helps FastAPI and FastAPI-MCP understand data shapes

class Item(BaseModel):
    name: str = Field(..., description="The name of the item", example="Laptop")
    price: float = Field(..., gt=0, description="The price of the item", example=999.99)
    is_offer: bool | None = Field(None, description="Optional flag indicating if it's a special offer", example=False)

class ItemResponse(BaseModel):
    item_id: int = Field(..., description="A unique ID assigned to the created item", example=123)
    item_details: Item # Nested model

class StatusResponse(BaseModel):
    status: str = Field(..., description="The current status of the agent", example="operational")
    version: str = Field(..., description="The agent's version", example="1.0.0")


# --- Create FastAPI Application ---
app = FastAPI(
    title="My MCP Agent API",
    description="An example API exposed as an MCP Agent using FastAPI-MCP.",
    version="1.0.0",
)

# --- Define API Endpoints ---
# FastAPI-MCP will automatically discover these decorated functions

@app.get(
    "/status",
    response_model=StatusResponse,
    summary="Get Agent Status", # Concise summary for docs/tools
    tags=["Agent Info"], # Group related endpoints/tools
)
async def get_agent_status():
    """
    Retrieves the current operational status and version of the agent.
    This is useful for health checks.
    """
    # In a real app, you might check database connections, etc.
    return StatusResponse(status="operational", version=app.version)

@app.post(
    "/items",
    response_model=ItemResponse,
    summary="Create New Item",
    tags=["Item Management"],
)
async def create_item(item: Item):
    """
    Creates a new item based on the provided data.

    - **item**: The item details including name and price.
    """
    print(f"Received item: Name={item.name}, Price={item.price}, Offer={item.is_offer}")
    # Simulate creating an item and assigning an ID
    new_item_id = hash(item.name + str(item.price)) % 10000 # Dummy ID generation
    print(f"Assigned ID: {new_item_id}")
    return ItemResponse(item_id=new_item_id, item_details=item)

@app.get(
    "/items/{item_id}",
    response_model=Item, # Assuming we just return the item details
    summary="Get Item by ID",
    tags=["Item Management"],
)
async def get_item(item_id: int = Field(..., description="The unique ID of the item to retrieve", example=456)):
    """
    Retrieves the details of a specific item by its unique ID.
    (This is a mock endpoint - returns a default item).
    """
    print(f"Request received for item ID: {item_id}")
    # In a real app, you would look this up in a database
    return Item(name=f"Sample Item {item_id}", price=float(item_id % 100), is_offer= (item_id % 2 == 0) )


# --- Integrate FastAPI-MCP ---

print(f"Initializing FastAPI-MCP...")
# Create the MCP server instance, linking it to our FastAPI app
# Providing the base_url is crucial for MCP clients to call the API correctly
mcp = FastApiMCP(
    app,
    base_url=API_BASE_URL,
    mount_path=MCP_MOUNT_PATH, # Where the /mcp endpoint lives
    # You could add filters here later using operation_ids or tags if needed
    # e.g., include_tags=["Item Management"]
)

# Mount the MCP server onto the FastAPI application
# This adds the necessary routes (like /mcp) defined by the MCP standard
mcp.mount()

print(f"MCP Server mounted at: {API_BASE_URL}{MCP_MOUNT_PATH}")
print(f"FastAPI App '{app.title}' v{app.version} ready.")
print("Available Tools (discovered by MCP):")
for route in app.routes:
    # Simple check to guess which routes might become tools (excluding MCP/docs/openapi)
    if hasattr(route, "path") and route.path not in [MCP_MOUNT_PATH, '/openapi.json', '/docs', '/redoc']:
         if hasattr(route, "name"):
            print(f"- {route.name} (mapped from path {route.path})")

# --- Run the Application (using Uvicorn) ---
if __name__ == "__main__":
    print(f"\nStarting Uvicorn server. Access the API at {API_BASE_URL}")
    print(f"API Docs available at: {API_BASE_URL}/docs")

    # Use uvicorn to run the 'app' instance defined in this file ('agent_app')
    uvicorn.run(
        "agent_app:app",
        host="127.0.0.1",
        port=8000,
        reload=True, # Reloads server automatically on code changes (great for development)
        log_level="info", # Show informational logs
    )