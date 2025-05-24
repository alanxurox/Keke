import asyncio
from typing import Optional
from chat_room.websocket_server import WebSocketServer, WebSocketMessage
from chat_room import ChatService, MessageRecord
from datetime import datetime
from agent_configs import list_agent_configs, get_agent_config
from base_agent import BaseAgent


class WebSocketBridge:
    def __init__(self, chat_service: ChatService, host: str = "localhost", port: int = 8765):
        self.chat_service = chat_service
        self.ws_server = WebSocketServer(host, port)
        self.running = False

    async def start(self):
        """Start the WebSocket bridge."""
        self.running = True

        # Register message handlers
        self.ws_server.register_handler("chat", self.handle_chat_message)
        self.ws_server.register_handler("command", self.handle_command)

        # Start WebSocket server
        await self.ws_server.start()

        # Greet the user
        await self.greet_user()

    async def greet_user(self):
        """Greet the user with available commands."""
        greeting = WebSocketMessage(
            type="system",
            sender="system",
            content="Welcome to the chat! Available commands:\n" +
                   "- Type your messages and press Enter to send\n" +
                   "- CHAT: Print the chat history\n" +
                   "- LOG: Toggle logging\n" +
                   "- AGENTS: Print the list of active agents\n" +
                   "- ADD <agent_name>: Add a new agent from a preset configuration\n" +
                   "- REMOVE <agent_name>: Remove an agent\n" +
                   "- RELOAD <agent_name>: Reload an agent with its configuration\n" +
                   "- CONFIGS: List all available agent configurations\n" +
                   "- EXIT: Quit the chat",
            timestamp=datetime.now().isoformat()
        )
        await self.ws_server.broadcast(greeting)

    async def stop(self):
        """Stop the WebSocket bridge."""
        self.running = False
        await self.ws_server.stop()

    async def handle_chat_message(self, message: WebSocketMessage):
        """Handle chat messages from WebSocket clients."""
        # Create a message record
        message_record = MessageRecord(
            sender=message.sender,
            message=message.content,
            timestamp=message.timestamp,
            receivers=["system"]  # Default to system for now
        )

        # Send to chat service
        self.chat_service.send_to_chat(message_record)

    async def handle_command(self, message: WebSocketMessage):
        """Handle command messages from WebSocket clients."""
        command = message.content.strip()

        if command == "CHAT":
            # Get chat history and send as WebSocket message
            for msg in self.chat_service.chat_history:
                unread_agents = [
                    r for r in msg.receivers if r not in msg.readers]
                content = f"From {msg.sender} Read by {msg.readers} Unread agents: {unread_agents}: {msg.message}"
                ws_msg = WebSocketMessage(
                    type="system",
                    sender="system",
                    content=content,
                    timestamp=datetime.now().isoformat()
                )
                await self.ws_server.broadcast(ws_msg)

        elif command == "LOG":
            self.chat_service.chat_logging = not self.chat_service.chat_logging
            ws_msg = WebSocketMessage(
                type="system",
                sender="system",
                content=f"Logging {'enabled' if self.chat_service.chat_logging else 'disabled'}",
                timestamp=datetime.now().isoformat()
            )
            await self.ws_server.broadcast(ws_msg)

        elif command == "AGENTS":
            active_agents = self.chat_service.get_active_agents()
            ws_msg = WebSocketMessage(
                type="system",
                sender="system",
                content=f"Active agents: {', '.join(active_agents)}",
                timestamp=datetime.now().isoformat()
            )
            await self.ws_server.broadcast(ws_msg)

        elif command == "CONFIGS":
            configs = list_agent_configs()
            ws_msg = WebSocketMessage(
                type="system",
                sender="system",
                content=f"Available agent configurations: {', '.join(configs)}",
                timestamp=datetime.now().isoformat()
            )
            await self.ws_server.broadcast(ws_msg)

        elif command.startswith("ADD "):
            config_name = command[4:].strip()
            config = get_agent_config(config_name)
            if config is None:
                ws_msg = WebSocketMessage(
                    type="system",
                    sender="system",
                    content=f"Configuration '{config_name}' not found.",
                    timestamp=datetime.now().isoformat()
                )
            else:
                agent_name = config['name']
                if agent_name in self.chat_service.agents:
                    ws_msg = WebSocketMessage(
                        type="system",
                        sender="system",
                        content=f"Agent {agent_name} already exists.",
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    new_agent = BaseAgent(**config)
                    self.chat_service.add_agent(new_agent)
                    ws_msg = WebSocketMessage(
                        type="system",
                        sender="system",
                        content=f"Added new agent: {agent_name} from config: {config_name}",
                        timestamp=datetime.now().isoformat()
                    )
            await self.ws_server.broadcast(ws_msg)

        elif command.startswith("REMOVE "):
            agent_name = command[7:].strip()
            if self.chat_service.remove_agent(agent_name):
                ws_msg = WebSocketMessage(
                    type="system",
                    sender="system",
                    content=f"Removed agent: {agent_name}",
                    timestamp=datetime.now().isoformat()
                )
            else:
                ws_msg = WebSocketMessage(
                    type="system",
                    sender="system",
                    content=f"Agent {agent_name} not found.",
                    timestamp=datetime.now().isoformat()
                )
            await self.ws_server.broadcast(ws_msg)

        elif command.startswith("RELOAD "):
            agent_name = command[7:].strip()
            if agent_name not in self.chat_service.agents:
                ws_msg = WebSocketMessage(
                    type="system",
                    sender="system",
                    content=f"Agent {agent_name} not found.",
                    timestamp=datetime.now().isoformat()
                )
            else:
                config = get_agent_config(agent_name)
                if config is None:
                    ws_msg = WebSocketMessage(
                        type="system",
                        sender="system",
                        content=f"Configuration '{agent_name}' not found.",
                        timestamp=datetime.now().isoformat()
                    )
                else:
                    new_agent = BaseAgent(**config)
                    if await self.chat_service.reload_agent(new_agent):
                        ws_msg = WebSocketMessage(
                            type="system",
                            sender="system",
                            content=f"Reloaded agent: {agent_name}",
                            timestamp=datetime.now().isoformat()
                        )
                    else:
                        ws_msg = WebSocketMessage(
                            type="system",
                            sender="system",
                            content=f"Failed to reload agent: {agent_name}",
                            timestamp=datetime.now().isoformat()
                        )
            await self.ws_server.broadcast(ws_msg)

        elif command == "REMINDERS":
            ws_msg = WebSocketMessage(
                type="system",
                sender="system",
                content=str(self.chat_service.reminder_service.reminders),
                timestamp=datetime.now().isoformat()
            )
            await self.ws_server.broadcast(ws_msg)

    def broadcast_chat_message(self, message_record: MessageRecord):
        """Broadcast a chat service message to WebSocket clients."""
        ws_message = WebSocketMessage(
            type="chat",
            sender=message_record.sender,
            content=message_record.message,
            timestamp=message_record.timestamp
        )
        asyncio.create_task(self.ws_server.broadcast(ws_message))
