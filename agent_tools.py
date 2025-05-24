import datetime
from typing import List, Optional
from chat_service.reminder_service import get_reminders, update_reminder, add_reminder, ReminderStatus
from agents import function_tool
from agent_configs import list_agent_configs, get_agent_config
from base_agent import BaseAgent
from chat_service import ChatService

# Global chat service instance that can be set by the application
_chat_service: Optional[ChatService] = None


def set_chat_service(service: ChatService):
    """Set the chat service instance to be used by the tools.

    Args:
        service: The ChatService instance to use
    """
    global _chat_service
    _chat_service = service


def get_chat_service() -> ChatService:
    """Get the current chat service instance.

    Returns:
        ChatService: The current chat service instance

    Raises:
        RuntimeError: If the chat service has not been initialized
    """
    if _chat_service is None:
        raise RuntimeError(
            "Chat service not initialized. Call set_chat_service() first.")
    return _chat_service


@function_tool
def current_time_tool() -> str:
    """Get the current time.
    Returns:
        str: The current time in the format "YYYY-MM-DD HH:MM"
    """
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M")


@function_tool
def add_reminder_tool(agent_id: str, task_description: str, due_datetime: str) -> str:
    """Add a reminder to the reminder service.
    Args:
        agent_id: The ID of the agent to send the reminder to
        task_description: The description of theh task to remind the agent to do
        due_datetime: The due date and time of the reminder in the format "YYYY-MM-DD HH:MM"
    Returns:
        str: The ID of the created reminder
    """
    new_reminder_id = add_reminder(task_description, due_datetime, agent_id)
    return new_reminder_id


@function_tool
def list_reminders_tool() -> List[dict]:
    """List all reminders.

    Returns:
       List[dict]: The list of reminders, with the reminder id, checked state, task, due_datetime, status, and agent_id
    """
    reminders = get_reminders()
    reminder_list = [
        {"reminder_id": reminder.id, "checked_state": reminder.checked, "task": reminder.task, "due_time": reminder.due_str, "status": reminder.status, "agent_id": reminder.agent_id} for reminder in reminders]
    return reminder_list


@function_tool
def finish_reminder_tool(reminder_id: str) -> bool:
    """Finish a reminder.
    Args:
        reminder_id: The ID of the reminder to finish
    Returns:
        bool: True if the reminder was finished, False otherwise
    """
    update_reminder(reminder_id, ReminderStatus.FINISHED, checked_state=True)
    return True


@function_tool
def add_agent_tool(config_name: str) -> str:
    """Add a new agent from a preset configuration.
    Args:
        config_name: The name of the configuration to use for the new agent
    Returns:
        str: The name of the newly added agent
    Raises:
        ValueError: If the configuration is not found
        RuntimeError: If the chat service is not initialized
    """
    config = get_agent_config(config_name)
    if config is None:
        raise ValueError(f"Configuration '{config_name}' not found")
    new_agent = BaseAgent(**config)
    chat_service = get_chat_service()
    chat_service.add_agent(new_agent)
    return new_agent.name


@function_tool
def remove_agent_tool(agent_name: str) -> bool:
    """Remove an agent from the chat.
    Args:
        agent_name: The name of the agent to remove
    Returns:
        bool: True if the agent was removed successfully, False otherwise
    Raises:
        RuntimeError: If the chat service is not initialized
    """
    chat_service = get_chat_service()
    return chat_service.remove_agent(agent_name)


@function_tool
async def reload_agent_tool(agent_name: str, preserve_memory: bool = True) -> bool:
    """Reload an agent with its configuration.
    Args:
        agent_name: The name of the agent to reload
        preserve_memory: Whether to preserve the agent's chat history (default: True)
    Returns:
        bool: True if the agent was reloaded successfully, False otherwise
    Raises:
        ValueError: If the configuration is not found
        RuntimeError: If the chat service is not initialized
    """
    config = get_agent_config(agent_name)
    if config is None:
        raise ValueError(f"Configuration '{agent_name}' not found")
    new_agent = BaseAgent(**config)
    chat_service = get_chat_service()
    return await chat_service.reload_agent(new_agent, preserve_memory=preserve_memory)


@function_tool
def list_agent_configs_tool() -> List[str]:
    """List all available agent configurations.
    Returns:
        List[str]: List of available configuration names
    """
    return list_agent_configs()


@function_tool
def list_active_agents_tool() -> List[str]:
    """List all currently active agents.
    Returns:
        List[str]: List of active agent names
    Raises:
        RuntimeError: If the chat service is not initialized
    """
    chat_service = get_chat_service()
    return chat_service.get_active_agents()


# Update the reminder_tools list to include the new agent management tools
agent_management_tools = [
    add_agent_tool,
    remove_agent_tool,
    reload_agent_tool,
    list_agent_configs_tool,
    list_active_agents_tool
]

reminder_tools = [
    add_reminder_tool,
    list_reminders_tool,
    finish_reminder_tool,
    current_time_tool
]
