import asyncio
import json
from datetime import datetime
from websocket_server import WebSocketMessage
from websockets.client import connect


class ChatRoomClient:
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
        """Receive and display messages from the server."""
        try:
            while self.running:
                message = await self.websocket.recv()
                data = json.loads(message)
                ws_message = WebSocketMessage(**data)
                print(f"\n[{ws_message.type.title()}] {ws_message.content}")
                print("> ", end="", flush=True)
        except Exception as e:
            print(f"\nError receiving message: {e}")
            self.running = False

    def print_help(self):
        """Print available commands."""
        print("\nAvailable commands:")
        print("CHAT - Print chat history")
        print("LOG - Toggle logging")
        print("AGENTS - List active agents")
        print("ADD <agent_name> - Add new agent")
        print("REMOVE <agent_name> - Remove agent")
        print("RELOAD <agent_name> - Reload agent")
        print("CONFIGS - List agent configurations")
        print("EXIT - Quit chat\n")

    async def handle_user_input(self):
        """Handle user input and send messages to the server."""
        self.print_help()
        print("> ", end="", flush=True)

        while self.running:
            try:
                user_input = await asyncio.get_event_loop().run_in_executor(None, lambda: input().strip())

                if user_input.upper() == "EXIT":
                    self.running = False
                    break
                elif user_input.upper() in ["CHAT", "LOG", "AGENTS", "CONFIGS"] or \
                        user_input.upper().startswith(("ADD ", "REMOVE ", "RELOAD ")):
                    await self.send_message("command", user_input)
                else:
                    await self.send_message("chat", user_input)

                print("> ", end="", flush=True)
            except Exception as e:
                print(f"\nError handling input: {e}")
                self.running = False

    async def run(self):
        """Run the terminal client."""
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
    client = ChatRoomClient()
    await client.run()


if __name__ == "__main__":
    asyncio.run(main())
