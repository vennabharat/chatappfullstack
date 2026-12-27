from mcp.server import MCPServer

from chatapp.BackEnd.Tools.crypto import crypto as get_crypto_price
from chatapp.BackEnd.Tools.weather import weather

mcp = MCPServer("MyChatApplication")

@mcp.tool(description="Get the current weather for a location.")
def get_weather(location: str) -> str: 
    return weather(location)

@mcp.tool(description="Get the current price of a cryptocurrency.")
def get_crypto(currency: str) -> str: 
    return get_crypto_price(currency)