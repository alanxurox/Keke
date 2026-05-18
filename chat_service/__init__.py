from .chat_service import ChatService, MessageRecord
from .chat_server import ChatServer
from .reminder_service import ReminderService, ReminderStatus
from .chat_demo import demo_hot_reload, demo_agent_collaboration
from .voice_service import VoiceService, VoiceConfig
from .memory_service import MemoryService, MemoryConfig
from .vector_store_service import VectorStoreService, VectorStoreConfig

GREETING = """
Welcome to the chat! Available commands:
- HISTORY: Print the chat history
- AGENTS: Print the list of active agents
- ADD <agent_name>: Add a new agent from a preset configuration
- REMOVE <agent_name>: Remove an agent
- RELOAD <agent_name>: Reload an agent with its configuration
- CONFIGS: List all available agent configurations
- EXIT: Quit the chat
"""

__all__ = ["ChatService", "MessageRecord",
           "ChatServer", "ReminderService", "ReminderStatus",
           "demo_hot_reload", "demo_agent_collaboration", "GREETING",
           "VoiceService", "VoiceConfig",
           "MemoryService", "MemoryConfig",
           "VectorStoreService", "VectorStoreConfig"]
