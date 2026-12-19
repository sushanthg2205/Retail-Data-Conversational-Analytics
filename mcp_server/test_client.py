
import asyncio
from pathlib import Path

from fastmcp import Client


async def main():
    server_path = Path("mcp_server/server.py")

    async with Client(server_path) as client:
        print("\nMCP CONNECTION SUCCESSFUL")

        tools = await client.list_tools()

        print("\nAVAILABLE ANALYTICS TOOLS:")
        for tool in tools:
            print(f"- {tool.name}")

        print("\nBUSINESS OVERVIEW:")
        result = await client.call_tool(
            "get_business_overview",
            {}
        )

        print(result.structured_content)


if __name__ == "__main__":
    asyncio.run(main())
