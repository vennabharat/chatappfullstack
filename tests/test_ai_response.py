import importlib
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from fastapi import HTTPException
from langchain_core.messages import ToolMessage

backend_app = importlib.import_module("chatapp.BackEnd.app")


class StubLLM:
    def __init__(self, responses):
        self.responses = iter(responses)
        self.bound_tools = None
        self.message_snapshots = []

    def bind_tools(self, tools):
        self.bound_tools = tools
        return self

    async def ainvoke(self, messages):
        self.message_snapshots.append(list(messages))
        return next(self.responses)


class AiResponseTests(unittest.IsolatedAsyncioTestCase):
    async def test_reports_unavailable_ollama_as_service_error(self):
        class UnavailableLLM:
            def bind_tools(self, tools):
                return self

            async def ainvoke(self, messages):
                raise httpx.ConnectError("Ollama is unavailable")

        with (
            patch.object(backend_app, "llm", UnavailableLLM()),
            self.assertRaises(HTTPException) as context,
        ):
            await backend_app.aiResponse("Hello")

        self.assertEqual(context.exception.status_code, 503)
        self.assertIn("Unable to connect to the OpenAI API", context.exception.detail)

    async def test_executes_selected_mcp_tool_and_loops_for_final_response(self):
        llm = StubLLM(
            [
                SimpleNamespace(
                    content="",
                    tool_calls=[
                        {
                            "name": "get_weather",
                            "args": {"location": "Paris"},
                            "id": "weather-call",
                        }
                    ],
                ),
                SimpleNamespace(content="It is hot and dry in Paris.", tool_calls=[]),
            ]
        )

        with patch.object(backend_app, "llm", llm):
            answer = await backend_app.aiResponse("What's the weather in Paris?")

        self.assertEqual(answer, "It is hot and dry in Paris.")
        self.assertEqual(
            [tool["name"] for tool in llm.bound_tools],
            ["get_weather", "get_crypto"],
        )
        self.assertIsInstance(llm.message_snapshots[1][-1], ToolMessage)
        self.assertIn("Paris", llm.message_snapshots[1][-1].content)

    async def test_crypto_mcp_tool_uses_currency_argument(self):
        result = await backend_app.mcp.call_tool(
            "get_crypto", {"currency": "bitcoin"}
        )

        self.assertFalse(result.is_error)
        self.assertIn("bitcoin", result.content[0].text)
