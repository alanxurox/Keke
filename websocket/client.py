import asyncio
from datetime import datetime
from websockets.client import connect
from .server import WebSocketMessage
from chat_service import GREETING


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
        print(GREETING)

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
                print(f"[{data.sender.title()}] {data.content}\n")
        except Exception as e:
            print(f"\nError receiving message: {e}")
            self.running = False

    async def handle_user_input(self):
        """Handle user input and send messages to the server."""

        while self.running:
            try:
                user_input = await asyncio.get_event_loop().run_in_executor(None, lambda: input().strip())

                if user_input.upper() == "EXIT":
                    self.running = False
                    break
                else:
                    await self.send_message("message", user_input)
            except Exception as e:
                print(f"\nError handling input: {e}")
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


async def main():
    client = WebSocketClient()
    await client.run()


if __name__ == "__main__":
    asyncio.run(main())
