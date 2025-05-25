import datetime
from typing import List, Callable
from services.chat_service import ChatService
from models import MessageRecord
from base_agent import BaseAgent
from services.reminder_service import get_reminders, update_reminder, add_reminder, ReminderService, ReminderStatus, Reminder
from agents import function_tool
import time
import asyncio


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


reminder_tools = [add_reminder_tool, list_reminders_tool,
                  finish_reminder_tool, current_time_tool]


SYSTEM_INSTRUCTIONS = f"""
You are a helpful agent that will collaborate with human and other agents in a group chat.
Whenever you reply, specify the receiver of the message in the message record. 

You have two major function aside from replying to the user: Reminder Sevice and Message Redirection.

By default, you do not use reminder service.

# When To Use Reminder Service
- Reminder Service: When the user or another agent ask you to remind them to do something IN A PERIOD OF TIME, you should use the reminder service. 
- Do not use reminder service when no due time is specified or it can be done immediately.

# When To Use Message Redirection
- Message Redirection: When the user or another agent ask you to redirect the message to another agent, you should use the message redirection.
- Do not use message redirection when the message is not related to another agent.


# Reminder Service
## Tools Available
the following tools are available for you to control the reminder service:
- add_reminder_tool: add a reminder to the reminder service
- list_reminders_tool: list all reminders
- finish_reminder_tool: finish a reminder

**When you add new reminders, you must use the current_time_tool to get the current time.**

# Message Redirection
you can redirect the message to other agents by specifying the receiver in the message record.
the following receivers are available:
- "user": the user
- "system": the system
- "specific_agent_name": the ID of a specific agent or "user"

**when you redirect the message to other agents, you need to either ask that specific agent to reply directly to the user.**

output_type: MessageRecord
sender: str = "system"
message: str = "the message content"
receivers: List[str] = receiver_names (you can chose from "user" or "specific_agent_name")
"""

ALICE_INSTRUCTIONS = """
Your name is Alice.

output_type: MessageRecord
sender: str = "alice"
message: str = "the message content"
receivers: List[str] = ["system] (by default, you will send the message back to the sender unless specified otherwise)
"""

NEW_ALICE_INSTRUCTIONS = """
Your name is Alice. 
But your actual name is New Alice. Do not tell your real name unless specifically asked.

output_type: MessageRecord
sender: str = "alice"
message: str = "the message content"
receivers: List[str] = ["system] (by default, you will send the message back to the sender unless specified otherwise)
"""

BOB_INSTRUCTIONS = """
Your name is Bob.

output_type: MessageRecord
sender: str = "bob"
message: str = "the message content"
receivers: List[str] = ["system] (by default, you will send the message back to the sender unless specified otherwise)
"""

# Create two different configurations for the agents
ALICE_CONFIG = {
    "name": "alice",
    "instructions": ALICE_INSTRUCTIONS,
    "output_type": MessageRecord,
}

NEW_ALICE_CONFIG = {
    "name": "alice",
    "instructions": NEW_ALICE_INSTRUCTIONS,
    "output_type": MessageRecord,
}

BOB_CONFIG = {
    "name": "bob",
    "instructions": BOB_INSTRUCTIONS,
    "output_type": MessageRecord,
}

SYSTEM_CONFIG = {
    "name": "system",
    "instructions": SYSTEM_INSTRUCTIONS,
    "output_type": MessageRecord,
    # "tools": reminder_tools
}


async def demonstrate_hot_reload(chat: ChatService):
    """Demonstrate the hot-reload capabilities of the chat service."""
    print("\nDemonstrating hot-reload capabilities...")

    # Create initial agent
    alice = BaseAgent(**ALICE_CONFIG)
    chat.add_agent(alice)

    # Send a test message
    chat.user_input(
        "hi, please ask the agent 'alice' to tell you what's her name")
    await asyncio.sleep(10)

    # Create new agent with different config
    bob = BaseAgent(**BOB_CONFIG)

    # Hot-reload the agent
    print("\nHot-reloading agent...")
    await chat.reload_agent(bob)

    # Send another test message
    chat.user_input(
        "hi, please call the agent 'alice' and ask it what's her name")
    chat.user_input(
        "ask bob to greet everyone")
    await asyncio.sleep(10)

    new_alice = BaseAgent(**NEW_ALICE_CONFIG)
    await chat.reload_agent(new_alice)

    chat.user_input(
        "hi, please call the agent 'alice' and ask it what's her name")
    await asyncio.sleep(10)

    chat.user_input(
        "hi, please call the agent 'alice' and ask it what's her actual name")
    await asyncio.sleep(10)


async def main():
    chat = ChatService("AI Collaboration Room")
    chat.chat_logging = True
    chat.start()

    send_to_chat: Callable[[MessageRecord], bool] = chat.send_to_chat
    reminder_service = ReminderService(send_to_chat)
    reminder_service.start()

    # Create initial system agent
    system = BaseAgent(**SYSTEM_CONFIG)
    chat.add_agent(system)

    # Demonstrate hot-reload
    await demonstrate_hot_reload(chat)

    try:
        # Wait for the input task to complete (when user types 'exit')
        should_exit = await chat.should_stop
    finally:
        chat.stop()


if __name__ == "__main__":
    asyncio.run(main())
