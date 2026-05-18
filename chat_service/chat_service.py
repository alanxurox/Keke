from typing import List, Dict
import re
import asyncio
from datetime import datetime
from pydantic import BaseModel, Field
from base_agent import BaseAgent
from agents import TResponseInputItem
from websocket import WebSocketServer, WebSocketMessage


class MessageRecord(BaseModel):
    """A message record in the group chat.

    Attributes:
        sender: The ID of the message sender
        message: The content of the message
        timestamp: When the message was sent
        receivers: List of agent IDs mentioned in the message, can be "user" or "system" or a valid agent ID
        readers: List of agent IDs that have read the message
    """
    sender: str
    message: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    receivers: List[str] = Field(default_factory=list)
    readers: List[str] = Field(default_factory=list)

    class Config:
        arbitrary_types_allowed = True


def format_log_message(message_record: MessageRecord) -> str:
    """Format a message record into a log message.

    Args:
        message_record: The message record to format

    Returns:
        str: Formatted log message
    """
    return f"""
--------------------------------
Time: {message_record.timestamp}
From: [{message_record.sender}]
To: {message_record.receivers}
Message: {message_record.message}
--------------------------------
"""


class ChatService:
    def __init__(self, name: str, ws_server: WebSocketServer = None):
        self.name = name
        self.agents: Dict[str, BaseAgent] = {}
        self.chat_history = []
        self.running = False
        self.chat_logging = False
        self.agent_ready_events: Dict[str, asyncio.Event] = {}
        self.agent_reload_locks: Dict[str, asyncio.Lock] = {}
        self.ws_server = ws_server

    def get_active_agents(self) -> List[str]:
        """Get a list of active agents."""
        active_agents = [agent_id for agent_id in self.agents.keys()]
        return active_agents

    # manage agents
    def add_agent(self, agent: BaseAgent) -> str:
        """Add an agent to the chat service."""
        agent_id = agent.name
        self.agents[agent_id] = agent
        self.agent_ready_events[agent_id] = asyncio.Event()
        self.agent_ready_events[agent_id].set()  # Initially agents are ready
        self.agent_reload_locks[agent_id] = asyncio.Lock()

        self._system_message(f"{agent_id} has joined the chat.")
        self.get_active_agents()
        return agent_id

    def remove_agent(self, agent_id: str) -> bool:
        """Remove an agent from the chat service."""
        if agent_id in self.agents:
            # Mark agent as busy before removal
            self._handle_agent_busy(agent_id)

            # Remove agent and its state
            del self.agents[agent_id]
            if agent_id in self.agent_ready_events:
                del self.agent_ready_events[agent_id]
            if agent_id in self.agent_reload_locks:
                del self.agent_reload_locks[agent_id]

            self._system_message(f"{agent_id} has left the chat.")
            return True
        return False

    async def reload_agent(self, new_agent: BaseAgent, preserve_memory: bool = True) -> bool:
        """
        Hot-reload an agent with new configuration.

        Args:
            new_agent: The new agent instance
            preserve_memory: If True, preserves the chat history from the old agent's memory

        Returns:
            bool: True if reload was successful, False otherwise
        """
        agent_id = new_agent.name
        if agent_id not in self.agents:
            self.add_agent(new_agent)
            print(f"\nAgent {agent_id} is not in the chat, just added\n")
            self.get_active_agents()
            return True

        async with self.agent_reload_locks[agent_id]:
            try:
                # Mark old agent as busy before replacing
                self._handle_agent_busy(agent_id)

                # If preserving memory, transfer the chat history from old agent
                if preserve_memory:
                    old_agent = self.agents[agent_id]
                    if hasattr(old_agent, 'chat_history') and hasattr(new_agent, 'chat_history'):
                        new_agent.chat_history = old_agent.chat_history

                # Update agent
                self.agents[agent_id] = new_agent

                # Reset the ready event for the new agent
                self.agent_ready_events[agent_id] = asyncio.Event()
                # New agent starts ready
                self.agent_ready_events[agent_id].set()

                self.get_active_agents()

                # Notify about reload
                memory_status = "with preserved memory" if preserve_memory else "with fresh memory"
                self._system_message(
                    f"\n{agent_id} has been reloaded {memory_status}.\n")

                return True
            except Exception as e:
                print(f"Error reloading agent {agent_id}: {e}")
                return False

    # manage messages
    def _parse_mentions(self, message: str) -> List[str]:
        """Extract @mentions from the message."""
        pattern = r'@(\w+)'
        return re.findall(pattern, message)

    def _system_message(self, message: str):
        message_record = MessageRecord(
            sender="system",
            message=f"System: {message}",
            receivers=["user"]
        )
        self.chat_history.append(message_record)
        print(f"[System] {message}\n")
        self._send_to_user([message_record])

    def send_to_chat(self, message_record: MessageRecord) -> bool:
        """Send a message to the group chat. The message must contains at least one @mention

        Args:
            sender_id: The ID of the sender
            message: The message to send

        Returns:
            True if the message was sent successfully, False otherwise
        """
        # Ensure the message contains at least one @mention

        self.chat_history.append(message_record)
        print(format_log_message(message_record))

        self._deliver_message(message_record)
        return True

    def _deliver_message(self, message_record: MessageRecord):
        """Deliver a message to all its receivers."""
        for receiver in message_record.receivers:
            if receiver == "user":
                self._send_to_user([message_record])
            elif receiver == "all":
                for agent_id in self.agents:
                    asyncio.create_task(
                        self._try_deliver_queued_messages(agent_id))
            else:
                asyncio.create_task(
                    self._try_deliver_queued_messages(receiver))

    def _send_to_user(self, message_records: List[MessageRecord]):
        """Parse the messages records and send the message to the user via WebSocket."""
        if not self.ws_server or not self.ws_server.running:
            print("WebSocket server is not running. Message not sent.")
            return

        for message_record in message_records:
            ws_message = WebSocketMessage(
                type="chat",
                sender=message_record.sender,
                content=message_record.message,
                timestamp=message_record.timestamp
            )
            asyncio.create_task(self.ws_server.broadcast(ws_message))
        self._read_message_records("user", message_records)

    def user_input(self, text: str):
        """Send the message from the user to the group chat. Wrap the message with @system to mention the system agent."""
        message: MessageRecord = MessageRecord(
            sender="user",
            message=text,
            receivers=["system"],
        )
        self.send_to_chat(message)

    def _read_message_records(self, agent_id: str, message_records: List[MessageRecord]):
        for message_record in message_records:
            message_record.readers.append(agent_id)

    def message_to_chat_history(self, agent_id: str, message_records: List[MessageRecord]) -> List[TResponseInputItem]:
        chat_history: List[TResponseInputItem] = []
        for message_record in message_records:
            if message_record.sender == agent_id:
                chat_history.append(
                    {"role": "assistant", "content": message_record.message})
            else:
                chat_history.append(
                    {"role": "user", "content": message_record.message})
        return chat_history

    async def _send_to_agent(self, agent_id: str, message_records: List[MessageRecord]):
        """Send all the unread messages to the mentioned agent.

        Args:
            agent_id: The ID of the specific agent to send the message to
            message_records: A list of message records to send
        """
        if agent_id not in self.agents:
            return

        try:
            # Mark agent as busy using the event system
            self._handle_agent_busy(agent_id)
            chat_history = self.message_to_chat_history(
                agent_id, message_records)
            message = await self.agents[agent_id].run(chat_history=chat_history)
            self.send_to_chat(message)
            self._read_message_records(agent_id, message_records)
            # Mark agent as ready again
            self._handle_agent_ready(agent_id)

        except Exception as e:
            print(f"Error sending message to {agent_id}: {e}")
            # Ensure agent is marked as ready even on error
            self._handle_agent_ready(agent_id)
            return None

    def _handle_agent_busy(self, agent_id: str):
        """Mark an agent as busy using the event system."""
        if agent_id in self.agent_ready_events:
            self.agent_ready_events[agent_id].clear()

    def _handle_agent_ready(self, agent_id: str):
        """Mark an agent as ready using the event system and deliver any pending messages."""
        if agent_id in self.agent_ready_events:
            self.agent_ready_events[agent_id].set()

    def _find_unread_messages(self, agent_id: str) -> List[MessageRecord]:
        """Check if the agent has unread messages."""
        unread_messages: List[MessageRecord] = [
            msg for msg in self.chat_history
            if agent_id in msg.receivers and agent_id not in msg.readers
        ]
        return unread_messages

    async def _try_deliver_queued_messages(self, agent_id: str):
        """Try to deliver queued messages to an agent if they're available."""
        # Check if agent exists and is ready
        if agent_id not in self.agents or not self.agent_ready_events[agent_id].is_set():
            return

        # Get unread messages once
        unread_messages = self._find_unread_messages(agent_id)
        if len(unread_messages) > 0:
            await self._send_to_agent(agent_id, unread_messages)

    async def start(self):
        """Start the chat service."""
        if not self.running:
            self.running = True

    async def stop(self):
        """Stop the chat service."""
        self.running = False

    def clear_chat_history(self):
        """Clear the chat history."""
        self.chat_history.clear()
        self._system_message("Chat history has been cleared.")
