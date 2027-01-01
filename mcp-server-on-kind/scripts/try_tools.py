# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==2.4.1"]
# ///
"""Try the MCP server without an AI: list its tools, and call each one.

  uv run --script scripts/try_tools.py                             starts server.py on the Mac
  uv run --script scripts/try_tools.py http://localhost:8000/mcp   uses the one in the cluster (step 10)
"""
# Get the tools we need (import = use code from a library)
import asyncio  # wait for answers (asynchronous code)
import sys  # read what you type after the file name (command-line arguments)
from pathlib import Path  # find files and folders (file paths)

from mcp import Client, StdioServerParameters  # talk to an MCP server (MCP client)

# Choose the server (if / else = a condition)
if len(sys.argv) > 1:
    # You typed an address, so use that server (HTTP, step 10)
    SERVER = sys.argv[1]
else:
    # You typed nothing, so start server.py on the Mac (stdio, as a subprocess)
    SERVER = StdioServerParameters(command="uv", args=["run", "--script", str(Path(__file__).parent.parent / "server.py")])

# The tools to try, and what we send to each one (dictionary = name: value, {} = empty)
CALLS = {
    "query_prometheus": {"query": "vllm:num_requests_waiting"},
    "list_pods": {},
    "list_deployments": {},
    "list_events": {},
}


# The main work (async function = it can wait for answers with "await")
async def main():
    # Connect, and disconnect at the end (with = context manager)
    async with Client(SERVER) as client:
        # Ask which tools the server has, and print their names
        tools = (await client.list_tools()).tools
        print("Tools:", ", ".join(tool.name for tool in tools))

        # Try every tool, one after another (for = a loop)
        for name, arguments in CALLS.items():
            # Use the tool and wait for its answer (tool call)
            result = await client.call_tool(name, arguments)
            # Print its name, and FAILED if there was an error (f"..." = f-string, a text with values inside)
            print(f"\n--- {name}{' FAILED' if result.is_error else ''}")
            # Print the answer: the same text that the AI will read
            print(result.content[0].text)


# Start the program (asyncio.run = starts the event loop, which runs async functions)
asyncio.run(main())
