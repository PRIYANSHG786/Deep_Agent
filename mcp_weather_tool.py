
import httpx
from langchain.tools import tool

MCP_URL = "http://127.0.0.1:8001/mcp"

@tool
async def get_weather(location: str) -> dict:
    """Get structured weather data from MCP server"""

    payload = {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "get_weather",
        "params": {"location": location}
    }

    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.post(MCP_URL, json=payload)
        response.raise_for_status()

        data = response.json()

        if "error" in data:
            raise RuntimeError(data["error"])

        content = data["result"]["content"][0]

        # ✅ Return JSON directly to the agent
        if content["type"] == "json":
            return content["json"]

        raise ValueError("Expected JSON response from MCP server")
