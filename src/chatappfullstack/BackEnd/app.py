import asyncio
import json
from contextlib import suppress

from fastapi import FastAPI
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_openai import ChatOpenAI
from dotenv import load_dotenv
from mcp.client.session import ClientSession
from mcp.shared.memory import create_client_server_memory_streams
from mcp.types import CallToolResult

from chatappfullstack.BackEnd.MCPServer.main import mcp

import os

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

app = FastAPI(title="FullStackChatApp")
llm = ChatOpenAI(model="gpt-4o-mini", api_key=api_key)


@app.get("/chat")
async def response(userQuery: str) -> str:
    async with create_client_server_memory_streams() as (client_streams, server_streams):
        server = mcp._lowlevel_server
        server_task = asyncio.create_task(
            server.run(
                server_streams[0],
                server_streams[1],
                server.create_initialization_options(),
            )
        )
        try:
            async with ClientSession(*client_streams) as session:
                await session.initialize()
                tools_result = await session.list_tools()
                tools = [
                    {
                        "type": "function",
                        "function": {
                            "name": tool.name,
                            "description": tool.description or "",
                            "parameters": tool.input_schema,
                        },
                    }
                    for tool in tools_result.tools
                ]
                llm_with_tools = llm.bind_tools(tools)
                messages = [HumanMessage(content=userQuery)]

                for _ in range(8):
                    assistant_message = await llm_with_tools.ainvoke(messages)
                    messages.append(assistant_message)
                    if not assistant_message.tool_calls:
                        answer = assistant_message.content
                        return answer if isinstance(answer, str) else json.dumps(answer)

                    for tool_call in assistant_message.tool_calls:
                        tool_call_id = tool_call.get("id")
                        if not tool_call_id:
                            raise RuntimeError("LLM returned a tool call without an ID")

                        tool_result = await session.call_tool(
                            tool_call["name"],
                            tool_call["args"],
                        )
                        if not isinstance(tool_result, CallToolResult):
                            raise RuntimeError(
                                f"MCP tool '{tool_call['name']}' did not return a tool result"
                            )

                        messages.append(
                            ToolMessage(
                                content=json.dumps(
                                    tool_result.model_dump(
                                        mode="json",
                                        by_alias=True,
                                        exclude_none=True,
                                    ),
                                    ensure_ascii=False,
                                ),
                                name=tool_call["name"],
                                tool_call_id=tool_call_id,
                                status="error" if tool_result.is_error else "success",
                            )
                        )

                raise RuntimeError("LLM exceeded the maximum number of tool-call rounds")
        finally:
            server_task.cancel()
            with suppress(asyncio.CancelledError):
                await server_task