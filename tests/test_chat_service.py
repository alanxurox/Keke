"""
Test the chat_service module.
"""

import pytest
import asyncio
from services.chat_service import ChatService
from base_agent import BaseAgent
from agent_configs import get_agent_config
from output_types import MessageRecord


@pytest.fixture
def chat_service():
    """Create a ChatService instance for testing."""
    return ChatService("Test Chat")


@pytest.fixture
def mock_agent():
    """Create a mock agent for testing."""
    config = get_agent_config("system")
    return BaseAgent(**config)


def test_chat_service_initialization(chat_service):
    """Test ChatService initialization."""
    assert chat_service.name == "Test Chat"
    assert chat_service.agents == {}
    assert chat_service.chat_history == []
    assert chat_service.running == False
    assert chat_service.chat_logging == False


def test_add_agent(chat_service, mock_agent):
    """Test adding an agent to the chat service."""
    agent_id = chat_service.add_agent(mock_agent)
    assert agent_id == mock_agent.name
    assert agent_id in chat_service.agents
    assert agent_id in chat_service.agent_ready_events
    assert agent_id in chat_service.agent_reload_locks
    # System message for agent joining
    assert len(chat_service.chat_history) == 1


def test_remove_agent(chat_service, mock_agent):
    """Test removing an agent from the chat service."""
    agent_id = chat_service.add_agent(mock_agent)
    assert chat_service.remove_agent(agent_id) == True
    assert agent_id not in chat_service.agents
    assert agent_id not in chat_service.agent_ready_events
    assert agent_id not in chat_service.agent_reload_locks
    assert len(chat_service.chat_history) == 2  # Join and leave messages


def test_remove_nonexistent_agent(chat_service):
    """Test removing a non-existent agent."""
    assert chat_service.remove_agent("nonexistent") == False


@pytest.mark.asyncio
async def test_send_to_chat(chat_service):
    """Test sending a message to the chat."""
    message = MessageRecord(
        sender="user",
        message="Hello @system",
        receivers=["system"]
    )
    assert chat_service.send_to_chat(message) == True
    assert len(chat_service.chat_history) == 1
    assert chat_service.chat_history[0] == message


def test_parse_mentions(chat_service):
    """Test parsing @mentions from messages."""
    message = "Hello @alice @bob @charlie"
    mentions = chat_service._parse_mentions(message)
    assert mentions == ["alice", "bob", "charlie"]


def test_get_active_agents(chat_service, mock_agent):
    """Test getting list of active agents."""
    chat_service.add_agent(mock_agent)
    active_agents = chat_service._get_active_agents()
    assert mock_agent.name in active_agents


@pytest.mark.asyncio
async def test_reload_agent(chat_service, mock_agent):
    """Test reloading an agent with new configuration."""
    agent_id = chat_service.add_agent(mock_agent)
    new_config = get_agent_config("system")
    new_agent = BaseAgent(**new_config)
    assert await chat_service.reload_agent(new_agent) == True
    assert agent_id in chat_service.agents
    assert chat_service.agents[agent_id] == new_agent


@pytest.mark.asyncio
async def test_reload_nonexistent_agent(chat_service):
    """Test reloading a non-existent agent."""
    new_config = get_agent_config("system")
    new_agent = BaseAgent(**new_config)
    # Should add the agent instead
    assert await chat_service.reload_agent(new_agent) == True


@pytest.mark.asyncio
async def test_user_input(chat_service):
    """Test user input handling."""
    chat_service.user_input("Hello @system")
    assert len(chat_service.chat_history) == 1
    message = chat_service.chat_history[0]
    assert message.sender == "user"
    assert message.message == "Hello @system"
    assert message.receivers == ["system"]


def test_system_message(chat_service):
    """Test system message creation."""
    chat_service._system_message("Test system message")
    assert len(chat_service.chat_history) == 1
    message = chat_service.chat_history[0]
    assert message.sender == "system"
    assert message.message == "System: Test system message"
    assert message.receivers == ["user"]


def test_message_to_chat_history(chat_service):
    """Test converting message records to chat history format."""
    message_records = [
        MessageRecord(sender="user", message="Hello", receivers=["system"]),
        MessageRecord(sender="system", message="Hi there", receivers=["user"])
    ]
    chat_history = chat_service.message_to_chat_history(
        "system", message_records)
    assert len(chat_history) == 2
    assert chat_history[0]["role"] == "user"
    assert chat_history[0]["content"] == "Hello"
    assert chat_history[1]["role"] == "assistant"
    assert chat_history[1]["content"] == "Hi there"


@pytest.mark.asyncio
async def test_find_unread_messages(chat_service):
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


def test_agent_busy_and_ready(chat_service, mock_agent):
    """Test marking agent as busy and ready."""
    agent_id = chat_service.add_agent(mock_agent)
    chat_service._handle_agent_busy(agent_id)
    assert not chat_service.agent_ready_events[agent_id].is_set()
    chat_service._handle_agent_ready(agent_id)
    assert chat_service.agent_ready_events[agent_id].is_set()
