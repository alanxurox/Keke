"""
Test the chat_service module.
"""

import pytest
import pytest_asyncio
import asyncio
from unittest.mock import AsyncMock, MagicMock
from chat_service import ChatService, MessageRecord
from base_agent import BaseAgent
from agent_configs import get_agent_config


@pytest_asyncio.fixture
async def chat_service():
    """Create a ChatService instance for testing."""
    service = ChatService("Test Chat")
    # Mock the WebSocket server to avoid actual WebSocket operations
    service.ws_server = AsyncMock()
    service.ws_server.broadcast = AsyncMock()
    return service


@pytest.fixture
def mock_agent():
    """Create a mock agent for testing."""
    config = get_agent_config("system")
    return BaseAgent(**config)


class TestChatServiceInitialization:
    """Test ChatService initialization and basic properties."""

    @pytest.mark.asyncio
    async def test_initialization(self, chat_service):
        """Test basic initialization of ChatService."""
        assert chat_service.name == "Test Chat"
        assert chat_service.agents == {}
        assert chat_service.chat_history == []
        assert chat_service.running == False
        assert chat_service.chat_logging == False

    @pytest.mark.asyncio
    async def test_start_stop(self, chat_service):
        """Test starting and stopping the chat service."""
        assert not chat_service.running
        await chat_service.start()
        assert chat_service.running
        await chat_service.stop()
        assert not chat_service.running


class TestAgentManagement:
    """Test agent management functionality."""

    @pytest.mark.asyncio
    async def test_add_agent(self, chat_service, mock_agent):
        """Test adding an agent to the chat service."""
        agent_id = chat_service.add_agent(mock_agent)

        # Verify agent was added correctly
        assert agent_id == mock_agent.name
        assert agent_id in chat_service.agents
        assert agent_id in chat_service.agent_ready_events
        assert agent_id in chat_service.agent_reload_locks

        # Verify system message was sent
        assert len(chat_service.chat_history) == 1
        system_msg = chat_service.chat_history[0]
        assert system_msg.sender == "system"
        assert f"{agent_id} has joined the chat" in system_msg.message

        # Allow async operations to complete
        await asyncio.sleep(0)

    @pytest.mark.asyncio
    async def test_remove_agent(self, chat_service, mock_agent):
        """Test removing an agent from the chat service."""
        # First add the agent
        agent_id = chat_service.add_agent(mock_agent)
        initial_history_length = len(chat_service.chat_history)

        # Remove the agent
        assert chat_service.remove_agent(agent_id) == True

        # Verify agent was removed
        assert agent_id not in chat_service.agents
        assert agent_id not in chat_service.agent_ready_events
        assert agent_id not in chat_service.agent_reload_locks

        # Verify system messages
        assert len(chat_service.chat_history) == initial_history_length + 1
        leave_msg = chat_service.chat_history[-1]
        assert leave_msg.sender == "system"
        assert f"{agent_id} has left the chat" in leave_msg.message

        await asyncio.sleep(0)

    @pytest.mark.asyncio
    async def test_remove_nonexistent_agent(self, chat_service):
        """Test removing a non-existent agent."""
        assert chat_service.remove_agent("nonexistent") == False

    @pytest.mark.asyncio
    async def test_get_active_agents(self, chat_service, mock_agent):
        """Test getting list of active agents."""
        chat_service.add_agent(mock_agent)
        active_agents = chat_service.get_active_agents()
        assert mock_agent.name in active_agents
        await asyncio.sleep(0)

    @pytest.mark.asyncio
    async def test_reload_agent(self, chat_service, mock_agent):
        """Test reloading an agent with new configuration."""
        # First add the agent
        agent_id = chat_service.add_agent(mock_agent)
        initial_history_length = len(chat_service.chat_history)

        # Create new agent with same name but different config
        new_config = get_agent_config("system")
        new_agent = BaseAgent(**new_config)

        # Reload the agent
        assert await chat_service.reload_agent(new_agent) == True

        # Verify agent was reloaded
        assert agent_id in chat_service.agents
        assert chat_service.agents[agent_id] == new_agent

        # Verify system message
        assert len(chat_service.chat_history) == initial_history_length + 1
        reload_msg = chat_service.chat_history[-1]
        assert reload_msg.sender == "system"
        assert f"{agent_id} has been reloaded" in reload_msg.message

        await asyncio.sleep(0)

    @pytest.mark.asyncio
    async def test_reload_nonexistent_agent(self, chat_service):
        """Test reloading a non-existent agent."""
        new_config = get_agent_config("system")
        new_agent = BaseAgent(**new_config)
        assert await chat_service.reload_agent(new_agent) == True
        assert new_agent.name in chat_service.agents
        await asyncio.sleep(0)


class TestMessageHandling:
    """Test message handling functionality."""

    @pytest.mark.asyncio
    async def test_send_to_chat(self, chat_service):
        """Test sending a message to the chat."""
        message = MessageRecord(
            sender="user",
            message="Hello @system",
            receivers=["system"]
        )
        assert chat_service.send_to_chat(message) == True
        assert len(chat_service.chat_history) == 1
        assert chat_service.chat_history[0] == message
        await asyncio.sleep(0)

    @pytest.mark.asyncio
    async def test_parse_mentions(self, chat_service):
        """Test parsing @mentions from messages."""
        message = "Hello @alice @bob @charlie"
        mentions = chat_service._parse_mentions(message)
        assert mentions == ["alice", "bob", "charlie"]

    @pytest.mark.asyncio
    async def test_system_message(self, chat_service):
        """Test system message creation."""
        chat_service._system_message("Test system message")
        assert len(chat_service.chat_history) == 1
        message = chat_service.chat_history[0]
        assert message.sender == "system"
        assert message.message == "System: Test system message"
        assert message.receivers == ["user"]
        await asyncio.sleep(0)

    @pytest.mark.asyncio
    async def test_user_input(self, chat_service):
        """Test user input handling."""
        chat_service.user_input("Hello @system")
        assert len(chat_service.chat_history) == 1
        message = chat_service.chat_history[0]
        assert message.sender == "user"
        assert message.message == "Hello @system"
        assert message.receivers == ["system"]
        await asyncio.sleep(0)


class TestMessageProcessing:
    """Test message processing and delivery functionality."""

    @pytest.mark.asyncio
    async def test_message_to_chat_history(self, chat_service):
        """Test converting message records to chat history format."""
        message_records = [
            MessageRecord(sender="user", message="Hello",
                          receivers=["system"]),
            MessageRecord(sender="system", message="Hi there",
                          receivers=["user"])
        ]
        chat_history = chat_service.message_to_chat_history(
            "system", message_records)
        assert len(chat_history) == 2
        assert chat_history[0]["role"] == "user"
        assert chat_history[0]["content"] == "Hello"
        assert chat_history[1]["role"] == "assistant"
        assert chat_history[1]["content"] == "Hi there"

    @pytest.mark.asyncio
    async def test_find_unread_messages(self, chat_service):
        """Test finding unread messages for an agent."""
        message = MessageRecord(
            sender="user",
            message="Hello @system",
            receivers=["system"]
        )
        assert chat_service.send_to_chat(message) == True
        unread_messages = chat_service._find_unread_messages("system")
        assert len(unread_messages) == 1
        assert unread_messages[0] == message
        await asyncio.sleep(0)

    @pytest.mark.asyncio
    async def test_agent_busy_and_ready(self, chat_service, mock_agent):
        """Test marking agent as busy and ready."""
        agent_id = chat_service.add_agent(mock_agent)

        # Test busy state
        chat_service._handle_agent_busy(agent_id)
        assert not chat_service.agent_ready_events[agent_id].is_set()

        # Test ready state
        chat_service._handle_agent_ready(agent_id)
        assert chat_service.agent_ready_events[agent_id].is_set()

        await asyncio.sleep(0)
