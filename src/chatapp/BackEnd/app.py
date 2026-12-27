import json
import os

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from langchain_core.messages import HumanMessage, ToolMessage
from langchain_openai import ChatOpenAI
from openai import APIConnectionError

from chatapp.BackEnd.MCPServer.main import mcp

load_dotenv()

openai_api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
if not openai_api_key:
    raise RuntimeError("OPENAI_API_KEY is missing or empty")

app = FastAPI(title="MyChatApplication")


llm = ChatOpenAI(model="gpt-4o-mini", temperature=0, api_key=openai_api_key)
MAX_TOOL_ITERATIONS = 5

@app.get("/chat")
async def aiResponse(query: str) -> str:
    mcp_tools = await mcp.list_tools()
    llm_with_tools = llm.bind_tools(
        [
            {
                "name": tool.name,
                "description": tool.description,
                "parameters": tool.input_schema,
            }
            for tool in mcp_tools
        ]
    )
    messages = [HumanMessage(content=query)]

    for _ in range(MAX_TOOL_ITERATIONS):
        try:
            response = await llm_with_tools.ainvoke(messages)
        except (httpx.RequestError, APIConnectionError) as exc:
            raise HTTPException(
                status_code=503,
                detail=(
                    "Unable to connect to the OpenAI API. "
                    "Check your network connection and API configuration."
                ),
            ) from exc
        messages.append(response)

        if not response.tool_calls:
            if isinstance(response.content, str):
                return response.content
            return json.dumps(response.content, default=str)

        for tool_call in response.tool_calls:
            result = await mcp.call_tool(tool_call["name"], tool_call["args"])
            if result.structured_content is not None:
                tool_output = json.dumps(result.structured_content, default=str)
            else:
                tool_output = "\n".join(
                    getattr(block, "text", str(block)) for block in result.content
                )
            if result.is_error:
                raise RuntimeError(tool_output or f"MCP tool {tool_call['name']} failed")

            messages.append(
                ToolMessage(content=tool_output, tool_call_id=tool_call["id"])
            )

    raise RuntimeError(
        f"Model exceeded the maximum of {MAX_TOOL_ITERATIONS} tool-call iterations"
    )