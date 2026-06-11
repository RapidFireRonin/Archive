
import importlib.metadata as md, mcp, anyio
print("mcp version:", md.version("mcp"))
print("anyio version:", md.version("anyio"))
print("mcp location:", mcp.__file__)

