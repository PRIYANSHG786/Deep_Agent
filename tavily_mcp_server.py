import uvicorn
import os
import json
import time
import logging

from dotenv import load_dotenv
from datetime import datetime
from typing import Any

from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from starlette.requests import Request

from fastmcp import FastMCP
from tavily import TavilyClient

# =========================
# LOAD ENV
# =========================
load_dotenv()

TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")

if not TAVILY_API_KEY:
    raise ValueError("TAVILY_API_KEY not found in environment")

tavily_client = TavilyClient(api_key=TAVILY_API_KEY)

# =========================
# MCP INIT
# =========================
mcp = FastMCP("Tavily MCP Server")

logger = logging.getLogger(__name__)
logger.setLevel(logging.INFO)


# =========================
# METRICS
# =========================
def emit_metric(namespace: str, metrics: dict, dimensions: dict = {}):
    emf_event = {
        "_aws": {
            "Timestamp": int(time.time() * 1000),
            "CloudWatchMetrics": [
                {
                    "Namespace": namespace,
                    "Dimensions": [list(dimensions.keys())] if dimensions else [],
                    "Metrics": [
                        {"Name": name, "Unit": unit}
                        for name, (_, unit) in metrics.items()
                    ],
                }
            ],
        },
        **dimensions,
        **{name: value for name, (value, _) in metrics.items()},
    }

    logger.info(json.dumps(emf_event))


# =========================
# MIDDLEWARE
# =========================
class RequestMetricsMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        duration = time.time() - start

        emit_metric(
            namespace="mcp",
            metrics={
                "RequestCount": (1, "Count"),
                "ResponseTime": (duration * 1000, "Milliseconds"),
            },
            dimensions={
                "Service": "tavily-mcp",
                "Method": request.method,
                "StatusCode": str(response.status_code),
            },
        )

        return response


# =========================
# TOOL
# =========================
@mcp.tool()
async def tavily_search(
    query: str,
    max_results: int = 5,
    search_depth: str = "advanced",
    include_answer: bool = True,
) -> str:
    """
    Web search tool using Tavily.

    Best for AI agents, research tasks, and real-time web info.
    """

    try:
        result = tavily_client.search(
            query=query,
            max_results=max_results,
            search_depth=search_depth,
            include_answer=include_answer,
            include_raw_content=False,
        )

        return json.dumps(result, indent=2, ensure_ascii=False)

    except Exception as e:
        return f"Tavily Search Error: {str(e)}"


# =========================
# HEALTHCHECK
# =========================
async def healthcheck_handler(request):
    return JSONResponse(
        {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "service": "tavily-mcp-server",
        }
    )


# =========================
# MAIN
# =========================
def main():
    middleware = [
        Middleware(RequestMetricsMiddleware),
        Middleware(
            CORSMiddleware,
            allow_origins=["*"],
            allow_methods=["*"],
            allow_headers=["*"],
        ),
    ]

    app = mcp.http_app(
        middleware=middleware,
        stateless_http=True,
        json_response=True,
    )

    app.add_route("/healthcheck", healthcheck_handler, methods=["GET"])

    host = os.getenv("MCP_HOST", "0.0.0.0")
    port = int(os.getenv("MCP_PORT", "8002"))

    uvicorn.run(app, host=host, port=port, ws="none")


# ⭐ THIS WAS MISSING
if __name__ == "__main__":
    main()