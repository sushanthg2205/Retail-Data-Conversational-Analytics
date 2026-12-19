
import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace

APP_DIR = Path(__file__).resolve().parents[1] / "app"
sys.path.insert(0, str(APP_DIR))

import conversational_engine
from conversational_engine import process_question


class FakeClient:
    def __init__(self, server_path):
        self.server_path = server_path

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return None

    async def call_tool(self, tool_name, arguments):
        return SimpleNamespace(
            is_error=False,
            structured_content={
                "total_revenue": 100000,
                "total_orders": 100
            }
        )


class FakeErrorClient(FakeClient):
    async def call_tool(self, tool_name, arguments):
        return SimpleNamespace(
            is_error=True,
            structured_content=None
        )


def test_unsupported_question():
    response = asyncio.run(
        process_question("What is the weather today?")
    )

    assert response["status"] == "unsupported"
    assert "message" in response
    assert "question" in response


def test_successful_question(monkeypatch):
    monkeypatch.setattr(
        conversational_engine,
        "Client",
        FakeClient
    )

    response = asyncio.run(
        process_question("What is our total revenue?")
    )

    assert response["status"] == "success"
    assert response["intent"] == "business_overview"
    assert response["tool"] == "get_business_overview"
    assert response["data"]["total_revenue"] == 100000


def test_mcp_tool_error(monkeypatch):
    monkeypatch.setattr(
        conversational_engine,
        "Client",
        FakeErrorClient
    )

    response = asyncio.run(
        process_question("What is our total revenue?")
    )

    assert response["status"] == "error"
    assert "message" in response


def test_main_demo(monkeypatch, capsys):

    async def fake_process_question(question):
        if "weather" in question.lower():
            return {
                "question": question,
                "status": "unsupported",
                "message": "Unsupported question"
            }

        return {
            "question": question,
            "status": "success",
            "tool": "get_business_overview",
            "data": {"total_revenue": 100000}
        }

    monkeypatch.setattr(
        conversational_engine,
        "process_question",
        fake_process_question
    )

    asyncio.run(conversational_engine.main())

    captured = capsys.readouterr()

    assert "What is our total revenue?" in captured.out
    assert "MCP TOOL:" in captured.out
    assert "ANALYTICS DATA:" in captured.out
    assert "STATUS: unsupported" in captured.out
    assert "MESSAGE: Unsupported question" in captured.out
