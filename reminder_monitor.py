import time
import datetime
import os
import re
from typing import List
import uuid  # For parsing the markdown file
import threading
from enum import Enum
from config import REMINDER_FILE_PATH, REMINDER_CHECK_INTERVAL


class ReminderStatus(Enum):
    PENDING = "pending"
    TRIGGERED = "triggered"
    FINISHED = "finished"
    CANCELLED = "cancelled"


class Reminder:
    """
    A class to represent a reminder.
    Attributes:
        id: The ID of the reminder.
        task: The description of the reminder.
        due_str: The due date and time of the reminder in the format "YYYY-MM-DD HH:MM"
        status: The status of the reminder. Can be "pending", "triggered", "finished", "cancelled"
        agent_id: the recipient of the reminder, Can be "user", "system", or "agent_id" (if given). Default is "user"
    """

    def __init__(self, checked: bool = False, id: str | None = None, task: str | None = None, due_str: str | None = None, status: str | None = None, agent_id: str | None = None):
        self.checked = checked
        self.id = id
        self.task = task
        self.due_str = due_str
        self.status = ReminderStatus(status)
        self.agent_id = agent_id


def parse_reminder_line(line: str) -> Reminder | None:
    """
    Parses a single line from the reminder file.

    # Format: - [ ] | ID | Task Description | Due DateTime (YYYY-MM-DD HH:MM) | Status | Agent_ID
    # Example: - [ ] | 1234567890 | Buy groceries | 2023-01-01 12:00 | pending | user

    """
    match = re.match(
        r"- \[( |x)\] \| (.*?) \| (.*?) \| (.*?) \| (.*?)(?:\s*\|\s*(.*?))?$", line)

    if match:
        parts = [p.strip() for p in match.groups()]
        return Reminder(
            checked=parts[0] == "x",
            id=parts[1],
            task=parts[2],
            due_str=parts[3],
            agent_id=parts[4] if parts[4] else "user",
            status=parts[5] if parts[5] else "pending"
        )
    return None


def ensure_reminder_file_exists() -> bool:
    """
    Checks if the reminder file exists.

    Returns:
        bool: True if the reminder file exists, False otherwise.
    """
    if not os.path.exists(REMINDER_FILE_PATH):
        print(
            f"Reminder file not found. Creating new file at {REMINDER_FILE_PATH}")
        with open(REMINDER_FILE_PATH, "w") as f:
            f.write("# Reminders\n\n")
        return False
    return True


def get_reminders() -> List[Reminder]:
    """
    Reads and parses all reminders from the markdown file.
    create the file if it doesn't exist

    Args:
        None

    Returns:
        list: A list of reminders
    """
    reminders = []
    if not ensure_reminder_file_exists():
        print(
            f"Reminder file not found. Creating new file at {REMINDER_FILE_PATH}")
        return reminders
    with open(REMINDER_FILE_PATH, "r") as f:
        for line in f:
            reminder = parse_reminder_line(line.strip())
            if reminder:
                reminders.append(reminder)
    return reminders


def save_reminders_to_markdown(reminders: List[Reminder]) -> bool:
    """
    Saves a list of reminders into a markdown file following the format

    # Format:  - [ ] | ID | Task Description | Due DateTime (YYYY-MM-DD HH:MM) | Status | agent_id
    """

    header = "# Reminders\n\n"
    body = "\n".join(
        [f"- [{'x' if reminder.checked else ' '}] | {reminder.id} | {reminder.task} | {reminder.due_str} | {reminder.agent_id} | {reminder.status.value}" for reminder in reminders])

    try:
        with open(REMINDER_FILE_PATH, "w") as f:
            f.write(header + body)
        return True
    except Exception as e:
        print(f"Error saving reminders to markdown: {e}")
        return False


def notify_user(reminder):
    """Displays a notification to the user."""
    # Simple print notification. You can expand this with system notifications.
    print("*" * 40)
    print(f"🔔 REMINDER 🔔")
    print(f"Task: {reminder.task}")
    print(f"Due: {reminder.due_str}")
    print("*" * 40)
    # Potentially call a function to mark as 'triggered' in the md file
    # For simplicity, we'll just print here. The 'finish' function will update the file.


def update_reminder(reminder_id: str, new_status: ReminderStatus | None = None, new_checked_state: bool | None = None) -> bool:
    """
    Updates the status or checked state of a reminder in the md file.

    Args:
        reminder_id: The ID of the reminder to update.
        new_status: The new status of the reminder. Can be "pending", "triggered", "finished"
        new_checked_state: The new checked state of the reminder. Can be True or False

    Returns:
        bool: True if the reminder was updated, False otherwise.
    """
    reminders = get_reminders()
    updated = False

    if new_status is None and new_checked_state is None:
        raise ValueError("new_status or new_checked_state must be provided")

    for reminder in reminders:
        if reminder.id == reminder_id:
            reminder.status = new_status
            reminder.checked = new_checked_state
            updated = True
            break

    # Sort reminders by due date and checked state
    reminders.sort(key=lambda x: (x.checked, x.due_str))

    if updated:
        save_reminders_to_markdown(reminders)
    return updated


def add_reminder(task_description: str, due_datetime_str: str, agent_id: str) -> bool:
    """
    Adds a reminder to the reminder file at the beginning of the list.
    Args:
        task_description: The description of the reminder.
        due_datetime_str: The due date and time of the reminder in the format "YYYY-MM-DD HH:MM"
        agent_id: The ID of the agent who will receive the reminder

    Returns:
        bool: True if the reminder was added, False otherwise.
    """
    reminders = get_reminders()
    new_reminder = Reminder(
        task=task_description,
        due_str=due_datetime_str,
        agent_id=agent_id,
        status=ReminderStatus.PENDING
    )

    # Insert at the beginning instead of appending
    reminders.insert(0, new_reminder)
    save_reminders_to_markdown(reminders)
    print(f"Reminder added: '{task_description}' with ID {new_reminder.id}")
    return True


class ReminderMonitor:
    def __init__(self):
        self._stop_event = threading.Event()
        self._thread = None
        self._lock = threading.Lock()

    def start(self):
        """Start the reminder monitor in a separate thread."""
        if self._thread is None or not self._thread.is_alive():
            self._stop_event.clear()
            self._thread = threading.Thread(target=self._monitor_loop)
            self._thread.daemon = True  # Thread will exit when main program exits
            self._thread.start()
            print("Reminder monitor started in background thread.")

    def stop(self):
        """Stop the reminder monitor thread."""
        if self._thread and self._thread.is_alive():
            self._stop_event.set()
            self._thread.join()
            print("Reminder monitor stopped.")

    def _monitor_loop(self):
        """Main monitoring loop that runs in a separate thread."""
        while not self._stop_event.is_set():
            try:
                with self._lock:  # Ensure thread-safe file operations
                    now = datetime.datetime.now()
                    reminders = get_reminders()

                    for reminder in reminders:
                        if reminder.status == ReminderStatus.PENDING:
                            try:
                                due_time = datetime.datetime.strptime(
                                    reminder.due_str, "%Y-%m-%d %H:%M")
                                if now >= due_time:
                                    notify_user(reminder)
                                    update_reminder(
                                        reminder.id, ReminderStatus.TRIGGERED)
                                    print(
                                        f"Reminder '{reminder.task}' triggered. Use 'finish' command to mark as done.")
                            except ValueError:
                                print(
                                    f"Warning: Could not parse due date for reminder: {reminder.task}")
                            except Exception as e:
                                print(
                                    f"An error occurred with reminder {reminder.id}: {e}")

            except Exception as e:
                print(f"Error in monitor loop: {e}")

            # Sleep with periodic checks for stop event
            for _ in range(REMINDER_CHECK_INTERVAL):
                if self._stop_event.is_set():
                    break
                time.sleep(1)


def display_menu():
    """Display the main menu options."""
    print("\n=== Reminder Manager ===")
    print("<add> Add new reminder")
    print("<list> List all reminders")
    print("<finish> Mark reminder as finished")
    print("<cancel> Cancel reminder")
    print("<exit> Exit")
    print("=====================")


def list_reminders():
    """Display all reminders in a formatted way."""
    reminders = get_reminders()
    if not reminders:
        print("\nNo reminders found.")
        return

    print("\nCurrent Reminders:")
    print("-" * 80)
    print(f"{'ID':<10} {'Status':<10} {'Due Date':<20} {'Task':<30}")
    print("-" * 80)

    for reminder in reminders:
        status_icon = {
            ReminderStatus.PENDING: "⏳",
            ReminderStatus.TRIGGERED: "🔔",
            ReminderStatus.FINISHED: "✅",
            ReminderStatus.CANCELLED: "❌"
        }.get(reminder.status, "?")

        print(
            f"{reminder.id:<10} {status_icon:<10} {reminder.due_str:<20} {reminder.task:<30}")


def add_reminder_interactive():
    """Interactive function to add a new reminder.
    due_datetime_str: The due date and time of the reminder in the format "YYYY-MM-DD HH:MM"
    """
    print("\nAdd New Reminder")
    print("---------------")

    task = input("Enter task description: ").strip()
    if not task:
        print("Task description cannot be empty.")
        return

    while True:
        due_datetime = input("Enter due date (YYYY-MM-DD HH:MM): ").strip()
        try:
            datetime.datetime.strptime(due_datetime, "%Y-%m-%d %H:%M")
            break
        except ValueError:
            print("Invalid date format. Please use YYYY-MM-DD HH:MM.")

    agent_id = "user"
    if add_reminder(task, due_datetime, agent_id):
        print("Reminder added successfully!")
    else:
        print("Failed to add reminder.")


def mark_reminder_finished():
    """Interactive function to mark a reminder as finished."""
    list_reminders()
    reminder_id = input(
        "\nEnter the ID of the reminder to mark as finished: ").strip()

    if update_reminder(reminder_id, ReminderStatus.FINISHED, True):
        print("Reminder marked as finished!")
    else:
        print("Failed to update reminder. Make sure the ID is correct.")


def cancel_reminder():
    """Interactive function to cancel a reminder."""
    list_reminders()
    reminder_id = input("\nEnter the ID of the reminder to cancel: ").strip()

    if update_reminder(reminder_id, ReminderStatus.CANCELLED, True):
        print("Reminder cancelled!")
    else:
        print("Failed to cancel reminder. Make sure the ID is correct.")


def print_help() -> None:
    """Print the available commands"""
    print("\nReminder System Commands:")
    print("  add <task> [due_datetime]")
    print("      - Add a new reminder")
    print("      - due_datetime format: YYYY-MM-DD HH:MM")
    print("  list")
    print("      - List all reminders")
    print("  finish <id>")
    print("      - Mark a reminder as finished")
    print("  cancel <id>")
    print("      - Mark a reminder as cancelled")
    print("  exit")
    print("      - Exit the program")
    print("  help")
    print("      - Show this help message")


def parse_command(command: str) -> tuple[str, str]:
    """Parse the command string into command and arguments.

    Args:
        command: The full command string entered by user

    Returns:
        tuple containing (command, arguments)
    """
    if not command:
        return "", ""

    parts = command.split(maxsplit=1)
    cmd = parts[0].lower()
    args = parts[1] if len(parts) > 1 else ""

    return cmd, args


def parse_add_args(args: str) -> tuple[str, str]:
    """Parse arguments for the add command.

    Args:
        args: The command arguments string

    Returns:
        tuple containing (task, due_datetime)
    """
    parts = args.split(" ", 1)
    task = parts[0]

    # Check if there are more arguments
    if len(parts) > 1:
        # Try to parse due_datetime
        remaining = parts[1].strip()
        due_datetime_match = re.search(
            r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2})', remaining)
        due_datetime = due_datetime_match.group(
            1) if due_datetime_match else None
    else:
        due_datetime = None

    return task, due_datetime


def main():
    """Main function to run the reminder manager."""
    print("Starting Reminder Manager...")
    print_help()

    reminder_monitor = ReminderMonitor()
    reminder_monitor.start()

    while True:
        try:
            command = input("\nEnter command: ").strip()
            cmd, args = parse_command(command)

            if not cmd:
                continue

            if cmd == "add":
                task, due_datetime = parse_add_args(args)
                if not task:
                    print("Task description cannot be empty.")
                    continue
                if not due_datetime:
                    print("Due datetime is required in format YYYY-MM-DD HH:MM")
                    continue
                if add_reminder(task, due_datetime, "user"):
                    print("Reminder added successfully!")
                else:
                    print("Failed to add reminder.")

            elif cmd == "list":
                list_reminders()

            elif cmd == "finish":
                if not args:
                    print("Please provide a reminder ID")
                    continue
                if update_reminder(args, ReminderStatus.FINISHED, True):
                    print("Reminder marked as finished!")
                else:
                    print("Failed to update reminder. Make sure the ID is correct.")

            elif cmd == "cancel":
                if not args:
                    print("Please provide a reminder ID")
                    continue
                if update_reminder(args, ReminderStatus.CANCELLED, True):
                    print("Reminder cancelled!")
                else:
                    print("Failed to cancel reminder. Make sure the ID is correct.")

            elif cmd == "help":
                print_help()

            elif cmd == "exit":
                print("\nShutting down Reminder Manager...")
                reminder_monitor.stop()
                break

            else:
                print(f"Unknown command: {cmd}")
                print_help()

        except KeyboardInterrupt:
            print("\nExiting Reminder System. Goodbye!")
            reminder_monitor.stop()
            break

        except Exception as e:
            print(f"Error: {str(e)}")


if __name__ == "__main__":
    main()
