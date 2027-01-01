# /// script
# requires-python = ">=3.11"
# dependencies = ["mcp==2.4.1"]
# ///
"""Try the MCP server without an AI: list its tools, and call each one.

  uv run --script scripts/try_tools.py                             starts server.py on the Mac
  uv run --script scripts/try_tools.py http://localhost:8000/mcp   uses the one in the cluster (step 10)
"""
# Tools that come with Python
import asyncio  # runs code that has to wait for answers
import sys  # reads what you type after the file name
from pathlib import Path  # works with files and folders

# From the MCP package: Client talks to an MCP server
from mcp import Client, StdioServerParameters

# Which MCP server do we use?
# sys.argv is a list: [0] is the name of this file, [1] is the first thing you typed after it
if len(sys.argv) > 1:
    SERVER = sys.argv[1]  # you typed an address: use that server (step 10)
else:
    # you typed nothing: start server.py on the Mac, with the command "uv run --script server.py"
    # __file__ is this file, .parent is its folder, .parent.parent is the project folder
    SERVER = StdioServerParameters(command="uv", args=["run", "--script", str(Path(__file__).parent.parent / "server.py")])

# The tools to try. Left: the name of the tool. Right: what we send to it ({} = nothing)
CALLS = {
    "query_prometheus": {"query": "vllm:num_requests_waiting"},
    "list_pods": {},
    "list_deployments": {},
    "list_events": {},
}


# "async" = this function can wait for answers. "await" = wait here until the answer comes
async def main():
    # Connect to the server. "with" closes the connection at the end, also after an error
    async with Client(SERVER) as client:
        # Ask the server: which tools do you have? Then print their names, with a comma between them
        tools = (await client.list_tools()).tools
        print("Tools:", ", ".join(tool.name for tool in tools))

        # Do this for every tool in CALLS
        for name, arguments in CALLS.items():
            # Use the tool and wait for its answer
            result = await client.call_tool(name, arguments)
            # Print the name of the tool. Add FAILED if something went wrong
            # f"..." puts values into the text, and \n is a new line
            print(f"\n--- {name}{' FAILED' if result.is_error else ''}")
            # Print the answer: the same text that the AI will read
            print(result.content[0].text)


# Start here: run main() and wait until it is finished
asyncio.run(main())
