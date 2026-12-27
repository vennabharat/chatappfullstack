from chatappfullstack.BackEnd.Tools.weatherTool import get_weather
from chatappfullstack.BackEnd.Tools.cryptoTool import get_crypto_currency

from mcp.server import MCPServer

mcp = MCPServer(title="FullStackChatApp")

@mcp.tool("weather")
def weather(location: str) -> str: 
    return get_weather(location)

@mcp.tool("crypto")
def crypto(crypto: str) -> str: 
    return get_crypto_currency(crypto)