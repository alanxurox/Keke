from chat_manager import MessageRecord, GroupChat
from base_agent import BaseAgent
from reminder_manager import get_reminders, update_reminder, add_reminder, ReminderMonitor, ReminderStatus
from agents import function_tool
import time
import asyncio


@function_tool
def add_reminder_tool(agent_id: str, message: str, due_datetime: str) -> str:
    """Add a reminder to the reminder manager.
    Args:
        agent_id: The ID of the agent to send the reminder to
        message: The message to send to the agent
        due_datetime: The due date and time of the reminder in the format "YYYY-MM-DD HH:MM"
    Returns:
        str: The ID of the created reminder
    """
    new_reminder = add_reminder(message, due_datetime, agent_id)
    print(f"Reminder added: '{message}' with ID {new_reminder.id}")
    return new_reminder.id


@function_tool
def list_reminders_tool(agent_id: str) -> str:
    """List all reminders.
    Args:
        agent_id: The ID of the agent to list the reminders for
    Returns:
        str: The list of reminders
    """
    reminders = get_reminders()
    return reminders


@function_tool
def finish_reminder_tool(agent_id: str, reminder_id: str) -> str:
    """Finish a reminder.
    Args:
        agent_id: The ID of the agent to finish the reminder
        reminder_id: The ID of the reminder to finish
    Returns:
        str: The ID of the finished reminder
    """
    update_reminder(reminder_id, ReminderStatus.FINISHED)
    return reminder_id


SYSTEM_INSTRUCTIONS = """
You are a helpful agent that will collaborate with human and other agents in a group chat.
Whenever you reply, specify the receiver of the message in the message record.

output_type: MessageRecord
sender: str = "system"
message: str = "the message content"
receivers: List[str] = receiver_names (you can chose from "user" or "specific_agent_name")

"""

agent_instructions = [
    {"name": "system", "instructions": SYSTEM_INSTRUCTIONS, "output_type": MessageRecord, "tools": [add_reminder_tool, list_reminders_tool, finish_reminder_tool]}]


async def main():
    chat = GroupChat("AI Collaboration Room")
    chat.chat_logging = True
    chat.start()
    reminder_monitor = ReminderMonitor()
    reminder_monitor.start()

    for agent_instruction in agent_instructions:
        chat.add_agent(BaseAgent(**agent_instruction))

    try:
        # Wait for the input task to complete (when user types 'exit')
        should_exit = await chat.should_stop
    finally:
        chat.stop()


if __name__ == "__main__":
    asyncio.run(main())
