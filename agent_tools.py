import datetime
from typing import List
from services.reminder_service import get_reminders, update_reminder, add_reminder, ReminderStatus
from agents import function_tool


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
