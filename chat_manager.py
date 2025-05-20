from typing import List, Dict
import re
import asyncio
from pprint import pprint
from base_agent import BaseAgent
from datetime import datetime
from pydantic import BaseModel, Field
from agents import TResponseInputItem


class MessageRecord(BaseModel):
    """A message record in the group chat.

    Attributes:
        sender: The ID of the message sender
        message: The content of the message
        timestamp: When the message was sent
        receivers: List of agent IDs mentioned in the message, must be "user" or "system" or a valid agent ID
        readers: List of agent IDs that have read the message
    """
    sender: str
    message: str
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    receivers: List[str] = Field(default_factory=list)
    readers: List[str] = Field(default_factory=list)

    class Config:
        arbitrary_types_allowed = True


class GroupChat:
    def __init__(self, name: str):
        self.name = name
        self.agents: Dict[str, BaseAgent] = {}
        self.chat_history = []
        self.running = False
        self.chat_logging = False
        self.agent_ready_events: Dict[str, asyncio.Event] = {}

    # manage agents
    def add_agent(self, agent: BaseAgent) -> str:
        """Add an agent to the group chat."""
        # Generate a unique agent ID if none provided
        self.agents[agent.name] = agent
        self.agent_ready_events[agent.name] = asyncio.Event()
        self.agent_ready_events[agent.name].set()  # Initially agents are ready

        self._system_message(f"{agent.name} has joined the chat.")
        return agent.name

    def remove_agent(self, agent_id: str) -> bool:
        """Remove an agent from the group chat."""
        if agent_id in self.agents:
            del self.agents[agent_id]
            self._system_message(f"{agent_id} has left the chat.")
            return True

    # manage messages
    def _parse_mentions(self, message: str) -> List[str]:
        """Extract @mentions from the message."""
        pattern = r'@(\w+)'
        return re.findall(pattern, message)

    def _system_message(self, message: str):

        message_record: MessageRecord = MessageRecord(
            sender="system",
            message=f"System: {message} @all",
            receivers=["user", "system"],
        )

        self._send_to_chat(message_record)

    def _send_to_chat(self, message_record: MessageRecord) -> bool:
        """Send a message to the group chat. The message must contains at least one @mention

        Args:
            sender_id: The ID of the sender
            message: The message to send

        Returns:
            True if the message was sent successfully, False otherwise
        """
        # Ensure the message contains at least one @mention

        self.chat_history.append(message_record)
        if self.chat_logging:
            print(
                f"[LOG] From {message_record.sender} to {message_record.receivers}: {message_record.message}")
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
        """Parse the messages records and send the message to the user."""
        # Clear the prompt by printing a newline and backspace
        print("\r", end="", flush=True)
        for message_record in message_records:
            message = message_record.message.replace("@user", "").strip()
            print(message)  # Print message without newline before
        self._read_message_records("user", message_records)
        # Restore the prompt
        print("> ", end="", flush=True)

    def user_input(self, text: str):
        """Send the message from the user to the group chat. Wrap the message with @system to mention the system agent."""
        message: MessageRecord = MessageRecord(
            sender="user",
            message=text,
            receivers=["system"],
        )
        self._send_to_chat(message)

    def _read_message_records(self, agent_id: str, message_records: List[MessageRecord]):
        for message_record in message_records:
            message_record.readers.append(agent_id)

    async def _send_to_agent(self, agent_id: str, message_records: List[MessageRecord]):
        """Send all the unread messages to the mentioned agent.

        Args:
            agent_id: The ID of the specific agent to send the message to
            message_records: A list of message records to send
        """

        agent = self.agents.get(agent_id)
        if agent:
            try:
                # Mark agent as busy using the event system
                self._handle_agent_busy(agent_id)

                # parse message_records to chat_history
                chat_history: List[TResponseInputItem] = []
                for records in message_records:
                    chat_history.append(
                        {"role": records.sender, "content": records.message})

                message = await agent.run(chat_history=chat_history)

                self._send_to_chat(message)
                self._read_message_records(agent_id, message_records)

                # Mark agent as ready again
                self._handle_agent_ready(agent_id)

                print()
            except Exception as e:
                print(f"Error sending message to {agent_id}: {e}")
                # Ensure agent is marked as ready even on error
                self._handle_agent_ready(agent_id)
                return None

    def _handle_agent_busy(self, agent_id: str):
        """Mark an agent as busy using the event system."""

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
        # Check if agent exists
        unread_messages = self._find_unread_messages(agent_id)
        if len(unread_messages) > 0 and self.agent_ready_events[agent_id].is_set():
            agent = self.agents.get(agent_id)
            if agent:
                unread_messages = self._find_unread_messages(agent_id)
                await self._send_to_agent(agent_id, unread_messages)
            else:
                # Agent doesn't exist, remove from queue
                del self.agent_ready_events[agent_id]
                print(f"Agent {agent_id} doesn't exist, removing from queue")

    async def handle_user_input(self):
        """Handle continuous user input in an asynchronous way."""
        print("\nWelcome to the AI Collaboration Room! Type your messages and press Enter to send.")
        print("Type 'CHAT' to print the chat history.")
        print("Type 'LOG' to toggle logging.")
        print("Type 'EXIT' to quit the chat.\n")
        print("> ", end="", flush=True)  # Initial prompt

        while self.running:
            try:
                # Get input from user using asyncio.get_event_loop().run_in_executor
                loop = asyncio.get_event_loop()
                user_input = await loop.run_in_executor(None, lambda: input().strip())

                if user_input == "CHAT":
                    pprint(self.chat_history)
                    # Restore prompt after chat history
                    print("> ", end="", flush=True)
                    continue
                elif user_input == "LOG":
                    self.chat_logging = not self.chat_logging
                    print(
                        f"Logging {'enabled' if self.chat_logging else 'disabled'}")
                    # Restore prompt after logging message
                    print("> ", end="", flush=True)
                    continue

                # Check if user wants to exit
                elif user_input == 'EXIT':
                    return True
                elif user_input == 'REMINDERS':
                    print(self.reminder_manager.reminders)
                    continue
                else:
                    # Send the message to the chat
                    self.user_input(user_input)
                    # Note: prompt is restored in _send_to_user after agent response

            except KeyboardInterrupt:
                return True
            except Exception as e:
                print(f"An error occurred: {e}")
                print("> ", end="", flush=True)  # Restore prompt after error
                return False

    # start and stop the group chat
    def start(self):
        """Start the group chat service."""
        if not self.running:
            self.running = True
            # We no longer need the _check_unread_messages task
            self.should_stop = asyncio.create_task(self.handle_user_input())

    def stop(self):
        """Stop the group chat service."""
        self.running = False
        self.reminder_manager.stop()
