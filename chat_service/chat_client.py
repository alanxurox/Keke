import asyncio
from websocket.client import WebSocketClient
from chat_service import GREETING


class ChatClient(WebSocketClient):
    def __init__(self, uri: str = "ws://localhost:8765"):
        super().__init__(uri)
        self.running = False

    async def run(self):
        self.running = True
        print(f"Connected to {self.uri}")
        print(GREETING)
        await self.connect()
        # Request unread messages after connecting
        await self.send_message("system", "RECONNECT")
        await super().run()


async def main():
    client = ChatClient()
    await client.run()


if __name__ == "__main__":
    asyncio.run(main())
