
"""
Retail AI Conversational Analytics - Conversational Engine

Connects the query router to MCP analytics tools.
"""

import asyncio
from pathlib import Path

from fastmcp import Client
from query_router import route_question

SERVER_PATH = (
    Path(__file__).resolve().parent.parent
    / "mcp_server"
    / "server.py"
)


async def process_question(question: str) -> dict:
    """Route a question and execute the matching MCP analytics tool."""

    routing = route_question(question)

    if routing["tool"] is None:
        return {
            "question": question,
            "status": "unsupported",
            "message": (
                "Sorry, I can only answer retail analytics questions "
                "about business performance, products, customers, "
                "categories and daily sales."
            )
        }

    async with Client(SERVER_PATH) as client:

        result = await client.call_tool(
            routing["tool"],
            routing["arguments"]
        )

        if result.is_error:
            return {
                "question": question,
                "status": "error",
                "message": "The analytics tool could not complete the request."
            }

        return {
            "question": question,
            "status": "success",
            "intent": routing["intent"],
            "tool": routing["tool"],
            "data": result.structured_content
        }


async def main():

    test_questions = [
        "What is our total revenue?",
        "Show me the top 5 products",
        "Which customer segment spends the most?",
        "Which category has the highest revenue?",
        "Show daily sales trends",
        "What is the weather today?"
    ]

    for question in test_questions:

        print("\n" + "=" * 70)
        print("QUESTION:", question)

        response = await process_question(question)

        print("STATUS:", response["status"])

        if response["status"] == "success":
            print("MCP TOOL:", response["tool"])
            print("ANALYTICS DATA:", response["data"])
        else:
            print("MESSAGE:", response["message"])


if __name__ == "__main__":
    asyncio.run(main())
