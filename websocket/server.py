from typing import Dict, Set, Optional, Callable, Awaitable
import json
import asyncio
from websockets.server import serve, WebSocketServerProtocol
from pydantic import BaseModel
from datetime import datetime


class WebSocketMessage(BaseModel):
    """A message sent over WebSocket."""
    type: str  # "chat", "system", "control"
    sender: str
    content: str
    timestamp: str


class WebSocketServer:
    def __init__(self, host: str = "localhost", port: int = 8765):
        self.host = host
        self.port = port
        self.clients: Set[WebSocketServerProtocol] = set()
        self.running = False
        self.server = None
        self.message_handlers: Dict[str, Callable[[
            WebSocketMessage], Awaitable[None]]] = {}

    async def start(self):
        """Start the WebSocket server."""
        self.running = True
        self.server = await serve(self.handle_client, self.host, self.port)
        print(f"WebSocket server started at ws://{self.host}:{self.port}")

    async def stop(self):
        """Stop the WebSocket server."""
        self.running = False
        if self.server:
            self.server.close()
            await self.server.wait_closed()
            print("WebSocket server stopped")

    def register_handler(self, message_type: str, handler: Callable[[WebSocketMessage], Awaitable[None]]):
        """Register a handler for a specific message type."""
        self.message_handlers[message_type] = handler

    async def handle_client(self, websocket: WebSocketServerProtocol):
        """Handle a new WebSocket client connection."""
        self.clients.add(websocket)
        try:
            async for message in websocket:
                try:
                    # Parse the message
                    data = json.loads(message)
                    ws_message = WebSocketMessage(**data)

                    # Call registered handler if exists
                    if ws_message.type in self.message_handlers:
                        await self.message_handlers[ws_message.type](ws_message)

                    # Broadcast to other clients
                    await self.broadcast(ws_message)
                except json.JSONDecodeError:
                    print(f"Invalid JSON message received: {message}")
                except Exception as e:
                    print(f"Error handling message: {e}")
        finally:
            self.clients.remove(websocket)

    async def broadcast(self, message: WebSocketMessage):
        """Broadcast a message to all connected clients."""
        if not self.clients:
            return

        message_json = message.model_dump_json()
        websockets_to_remove = set()

        for client in self.clients:
            try:
                await client.send(message_json)
            except Exception as e:
                print(f"Error sending message to client: {e}")
                websockets_to_remove.add(client)

        # Remove disconnected clients
        for client in websockets_to_remove:
            self.clients.remove(client)
