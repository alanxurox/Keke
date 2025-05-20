import datetime
from typing import List, Callable
from services.chat_service import MessageRecord, ChatService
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
    # print(f"Reminder added: '{task_description}' with ID {new_reminder_id}")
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


SYSTEM_INSTRUCTIONS = f"""
You are a helpful agent that will collaborate with human and other agents in a group chat.
Whenever you reply, specify the receiver of the message in the message record.

the following tools are available:
- add_reminder_tool: add a reminder to the reminder service
- list_reminders_tool: list all reminders
- finish_reminder_tool: finish a reminder

you must use the reminder tools whenever needed. 

when you add new reminders, you must use the current_time_tool to get the current time.

output_type: MessageRecord
sender: str = "system"
message: str = "the message content"
receivers: List[str] = receiver_names (you can chose from "user" or "specific_agent_name")

"""

agent_instructions = [
    {"name": "system", "instructions": SYSTEM_INSTRUCTIONS, "output_type": MessageRecord, "tools": [add_reminder_tool, list_reminders_tool, finish_reminder_tool, current_time_tool]}]


async def main():
    chat = ChatService("AI Collaboration Room")
    # chat.chat_logging = True
    chat.start()
    send_to_chat: Callable[[MessageRecord], bool] = chat.send_to_chat
    reminder_service = ReminderService(send_to_chat)
    await reminder_service.start()

    for agent_instruction in agent_instructions:
        chat.add_agent(BaseAgent(**agent_instruction))

    try:
        # Wait for the input task to complete (when user types 'exit')
        should_exit = await chat.should_stop
    finally:
        chat.stop()


if __name__ == "__main__":
    asyncio.run(main())
