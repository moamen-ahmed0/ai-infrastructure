# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==2.4.1"]
# ///
"""Try the MCP server without an AI: list its tools, and call each one.

  uv run --script scripts/try_tools.py                             starts server.py on the Mac
  uv run --script scripts/try_tools.py http://localhost:8000/mcp   uses the one in the cluster (step 10)
"""
import asyncio
import sys
from pathlib import Path

from mcp import Client, StdioServerParameters

if len(sys.argv) > 1:
    SERVER = sys.argv[1]
else:
    SERVER = StdioServerParameters(command="uv", args=["run", "--script", str(Path(__file__).parent.parent / "server.py")])
CALLS = {
    "query_prometheus": {"query": "vllm:num_requests_waiting"},
    "list_pods": {},
    "list_deployments": {},
    "list_events": {},
}


async def main():
    async with Client(SERVER) as client:
        tools = (await client.list_tools()).tools
        print("Tools:", ", ".join(tool.name for tool in tools))
        for name, arguments in CALLS.items():
            result = await client.call_tool(name, arguments)
            print(f"\n--- {name}{' FAILED' if result.is_error else ''}")
            print(result.content[0].text)


asyncio.run(main())
