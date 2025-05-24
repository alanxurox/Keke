import asyncio
from websocket import WebSocketServer, WebSocketMessage
from chat_service import ChatService, MessageRecord
from datetime import datetime
from agent_configs import list_agent_configs, get_agent_config
from base_agent import BaseAgent


def format_message(msg: MessageRecord) -> str:
    """Format a chat history message into a readable string.

    Args:
        msg: The message record to format
        unread_agents: List of agents who haven't read the message

    Returns:
        str: Formatted message string
    """

    unread_agents = [r for r in msg.receivers if r not in msg.readers]
    message = f"""
--------------------------------
Time: {msg.timestamp}
From: {msg.sender}
To: {', '.join(msg.receivers) if msg.receivers else 'None'}
Message: {msg.message}
Read by: {', '.join(msg.readers) if msg.readers else 'None'}
Unread by: {', '.join(unread_agents) if unread_agents else 'None'}
--------------------------------
"""
    return message


class ChatServer:
    def __init__(self, host: str = "localhost", port: int = 8765):
        self.ws_server = WebSocketServer(host, port)
        self.chat_service = ChatService(
            name="Chat Server", ws_server=self.ws_server)
        self.running = False

    async def start(self):
        """Start the WebSocket server."""
        self.running = True

        # Register message handler
        self.ws_server.register_handler("message", self.handle_message)

        # Start WebSocket server
        await self.ws_server.start()

    async def stop(self):
        """Stop the WebSocket server."""
        self.running = False
        await self.ws_server.stop()

    async def handle_message(self, message: WebSocketMessage):
        """Handle all messages from WebSocket clients."""
        content = message.content.strip()

        # Handle system commands
        if content == "HISTORY":
            await self._handle_history_command()
        elif content == "AGENTS":
            await self._handle_agents_command()
        elif content == "CONFIGS":
            await self._handle_configs_command()
        elif content == "CLEAR":
            await self._handle_clear_command()
        elif content.startswith("ADD "):
            await self._handle_add_command(content[4:].strip())
        elif content.startswith("REMOVE "):
            await self._handle_remove_command(content[7:].strip())
        elif content.startswith("RELOAD "):
            await self._handle_reload_command(content[7:].strip())
        elif content == "RECONNECT":
            await self._handle_reconnect_command()
        else:
            await self._handle_chat_message(message)

    async def _handle_reconnect_command(self):
        """Handle the RECONNECT command."""
        unread_messages = self.chat_service._find_unread_messages("user")
        if unread_messages:
            self.chat_service._send_to_user(unread_messages)

    async def _handle_history_command(self):
        """Handle the HISTORY command."""
        message = ""
        for msg in self.chat_service.chat_history:
            message += format_message(msg)

        ws_msg = WebSocketMessage(
            type="system",
            sender="system",
            content=message + "\n",
            timestamp=datetime.now().isoformat()
        )
        await self.ws_server.broadcast(ws_msg)

    async def _handle_agents_command(self):
        """Handle the AGENTS command."""
        active_agents = self.chat_service.get_active_agents()
        ws_msg = WebSocketMessage(
            type="system",
            sender="system",
            content=f"Active agents: {', '.join(active_agents)}",
            timestamp=datetime.now().isoformat()
        )
        await self.ws_server.broadcast(ws_msg)

    async def _handle_configs_command(self):
        """Handle the CONFIGS command."""
        configs = list_agent_configs()
        ws_msg = WebSocketMessage(
            type="system",
            sender="system",
            content=f"Available Configurations:\n" +
            "\n".join(f"- {config}" for config in configs),
            timestamp=datetime.now().isoformat()
        )
        await self.ws_server.broadcast(ws_msg)

    async def _handle_clear_command(self):
        """Handle the CLEAR command."""
        self.chat_service.clear_chat_history()
        ws_msg = WebSocketMessage(
            type="system",
            sender="system",
            content="Chat history has been cleared.",
            timestamp=datetime.now().isoformat()
        )
        await self.ws_server.broadcast(ws_msg)

    async def _handle_add_command(self, config_name: str):
        """Handle the ADD command."""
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

    async def _handle_remove_command(self, agent_name: str):
        """Handle the REMOVE command."""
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

    async def _handle_reload_command(self, agent_name: str):
        """Handle the RELOAD command."""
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

    async def _handle_chat_message(self, message: WebSocketMessage):
        """Handle regular chat messages."""
        message_record = MessageRecord(
            sender=message.sender,
            message=message.content,
            timestamp=message.timestamp,
            receivers=["system"]  # Default to system for now
        )
        self.chat_service.send_to_chat(message_record)

    def broadcast_chat_message(self, message_record: MessageRecord):
        """Broadcast a chat service message to WebSocket clients."""
        ws_message = WebSocketMessage(
            type="chat",
            sender=message_record.sender,
            content=message_record.message,
            timestamp=message_record.timestamp
        )
        asyncio.create_task(self.ws_server.broadcast(ws_message))
