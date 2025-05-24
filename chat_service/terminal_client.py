import asyncio
from websocket import WebSocketClient


class TerminalClient(WebSocketClient):
    def __init__(self, uri: str = "ws://localhost:8765"):
        super().__init__(uri)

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


async def main():
    client = TerminalClient()
    await client.run()


if __name__ == "__main__":
    asyncio.run(main())
