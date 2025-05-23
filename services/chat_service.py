from typing import List, Dict, Optional
import re
import asyncio
from pprint import pprint
from base_agent import BaseAgent
from datetime import datetime
from pydantic import BaseModel, Field
from agents import TResponseInputItem

from agent_configs import list_agent_configs, get_agent_config


from typing import List
from datetime import datetime
from pydantic import BaseModel, Field
from agents import Tool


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


class ChatService:
    def __init__(self, name: str):
        self.name = name
        self.agents: Dict[str, BaseAgent] = {}
        self.chat_history = []
        self.running = False
        self.chat_logging = False
        self.agent_ready_events: Dict[str, asyncio.Event] = {}
        self.agent_reload_locks: Dict[str, asyncio.Lock] = {}

    def get_active_agents(self) -> List[str]:
        """Get a list of active agents."""
        active_agents = [agent_id for agent_id in self.agents.keys()]
        print(active_agents)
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

    async def reload_agent(self, new_agent: BaseAgent) -> bool:
        """
        Hot-reload an agent with new configuration.

        Args:
            new_agent: The new agent instance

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

                # Update agent
                self.agents[agent_id] = new_agent

                # Reset the ready event for the new agent
                self.agent_ready_events[agent_id] = asyncio.Event()
                # New agent starts ready
                self.agent_ready_events[agent_id].set()

                self.get_active_agents()

                # Notify about reload
                self._system_message(
                    f"\n{agent_id} has been reloaded with new configuration.\n")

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

        message_record: MessageRecord = MessageRecord(
            sender="system",
            message=f"System: {message}",
            receivers=["user"],
        )

        self.send_to_chat(message_record)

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

            print()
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

    def _greet_user(self):
        """Greet the user."""
        print("Type your messages and press Enter to send.")
        print("Type 'CHAT' to print the chat history.")
        print("Type 'LOG' to toggle logging.")
        print("Type 'AGENTS' to print the list of active agents.")
        print("Type 'ADD <agent_name>' to add a new agent from a preset configuration.")
        print("Type 'REMOVE <agent_name>' to remove an agent.")
        print("Type 'RELOAD <agent_name>' to reload an agent with its configuration.")
        print("Type 'CONFIGS' to list all available agent configurations.")
        print("Type 'EXIT' to quit the chat.\n")

    async def handle_user_input(self):
        """Handle continuous user input in an asynchronous way."""
        print("> ", end="", flush=True)  # Initial prompt

        while self.running:
            try:
                # Get input from user using asyncio.get_event_loop().run_in_executor
                loop = asyncio.get_event_loop()
                user_input = await loop.run_in_executor(None, lambda: input().strip())

                if user_input == "CHAT":
                    print("\nChat history:")
                    for message_record in self.chat_history:
                        unread_agents = [
                            r for r in message_record.receivers if r not in message_record.readers]
                        print(
                            f"From {message_record.sender} Read by {message_record.readers} Unread agents: {unread_agents}: {message_record.message}")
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
                elif user_input == "AGENTS":
                    active_agents = self.get_active_agents()
                    print("\nActive agents:", active_agents)
                    print("> ", end="", flush=True)
                    continue
                elif user_input == "CONFIGS":
                    configs = list_agent_configs()
                    print("\nAvailable agent configurations:", configs)
                    print("> ", end="", flush=True)
                    continue
                elif user_input.startswith("ADD "):
                    print(
                        f"Adding agent from config: {user_input[4:].strip()}")
                    config_name = user_input[4:].strip()
                    config = get_agent_config(config_name)
                    if config is None:
                        print(f"\nConfiguration '{config_name}' not found.")
                    else:
                        agent_name = config.name
                        if agent_name in self.agents:
                            print(f"\nAgent {agent_name} already exists.")
                        else:
                            new_agent = BaseAgent(**config)
                            self.add_agent(new_agent)
                            print(
                                f"\nAdded new agent: {agent_name} from config: {config_name}")
                    print("> ", end="", flush=True)
                    continue
                elif user_input.startswith("REMOVE "):
                    agent_name = user_input[7:].strip()
                    if self.remove_agent(agent_name):
                        print(f"\nRemoved agent: {agent_name}")
                    else:
                        print(f"\nAgent {agent_name} not found.")
                    print("> ", end="", flush=True)
                    continue
                elif user_input.startswith("RELOAD "):
                    agent_name = user_input[7:].strip()
                    if agent_name not in self.agents:
                        print(f"\nAgent {agent_name} not found.")
                    else:
                        config = get_agent_config(agent_name)
                        if config is None:
                            print(f"\nConfiguration '{agent_name}' not found.")
                        else:
                            new_agent = BaseAgent(**config.model_dump())
                            if await self.reload_agent(new_agent):
                                print(f"\nReloaded agent: {agent_name}")
                            else:
                                print(
                                    f"\nFailed to reload agent: {agent_name}")
                    print("> ", end="", flush=True)
                    continue
                elif user_input == 'EXIT':
                    return True
                elif user_input == 'REMINDERS':
                    print(self.reminder_service.reminders)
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
        """Start the chat service."""
        if not self.running:
            self._greet_user()
            self.running = True
            self.should_stop = asyncio.create_task(self.handle_user_input())

    def stop(self):
        """Stop the chat service."""
        self.running = False
