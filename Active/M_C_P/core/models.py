# core/models.py
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any

class ToolDefinition(BaseModel):
    """Defines the metadata for a custom function tool."""
    name: str
    description: str = ""
    function_file_path: str
    # parameters_schema: Optional[Dict[str, Any]] = None # Usually inferred

class AgentDefinition(BaseModel):
    """Defines the configuration for an agent."""
    name: str
    instructions: str = "You are a helpful assistant."
    # Use simple dict/list defaults directly for this test
    model_config: Dict[str, Any] = {"model": "o3-mini"} 
    tool_names: List[str] = []
    handoff_agent_names: List[str] = []
    # output_type_str: Optional[str] = None
