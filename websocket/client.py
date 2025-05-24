import asyncio
from datetime import datetime
from websockets.client import connect
from .server import WebSocketMessage


class WebSocketClient:
    def __init__(self, uri: str = "ws://localhost:8765"):
        self.uri = uri
        self.websocket = None
        self.running = False

    async def connect(self):
        """Connect to the WebSocket server."""
        self.websocket = await connect(self.uri)
        self.running = True
        print(f"Connected to {self.uri}")

    async def disconnect(self):
        """Disconnect from the WebSocket server."""
        if self.websocket:
            await self.websocket.close()
            self.running = False
            print("Disconnected from server")

    async def send_message(self, message_type: str, content: str):
        """Send a message to the server."""
        if not self.websocket:
            print("Not connected to server")
            return

        message = WebSocketMessage(
            type=message_type,
            sender="user",
            content=content,
            timestamp=datetime.now().isoformat()
        )
        await self.websocket.send(message.model_dump_json())

    async def receive_messages(self):
        """Receive messages from the server."""
        try:
            while self.running:
                message = await self.websocket.recv()
                data = WebSocketMessage.model_validate_json(message)
                print(f"\n[{data.type.title()}] {data.content}")
                print("> ", end="", flush=True)
        except Exception as e:
            print(f"\nError receiving message: {e}")
            self.running = False

    async def run(self):
        """Run the client."""
        try:
            await self.connect()
            receive_task = asyncio.create_task(self.receive_messages())
            await self.handle_user_input()
            receive_task.cancel()
            await self.disconnect()
        except Exception as e:
            print(f"Error running client: {e}")
            await self.disconnect()

    async def handle_user_input(self):
        """Handle user input. To be implemented by subclasses."""
        raise NotImplementedError(
            "Subclasses must implement handle_user_input")
