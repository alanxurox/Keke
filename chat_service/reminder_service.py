import time
import datetime
import os
import re
from typing import List
import asyncio
from enum import Enum
from config import REMINDER_FILE_PATH
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
from chat_service import MessageRecord, ChatServer
from websocket import WebSocketMessage
from config import REMINDER_DEBUG


class ReminderStatus(Enum):
    PENDING = "pending"
    NOTIFIED = "notified"
    FINISHED = "finished"
    CANCELLED = "cancelled"


class Reminder:
    """
    A class to represent a reminder.
    Attributes:
        id: The ID of the reminder.
        task: The description of the reminder.
        due_str: The due date and time of the reminder in the format "YYYY-MM-DD HH:MM:SS"
        status: The status of the reminder. Can be "pending", "notified", "finished", "cancelled"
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

    # Format: - [ ] | ID | Task Description | Due DateTime (YYYY-MM-DD HH:MM:SS) | Status | Agent_ID
    # Example: - [ ] | 1234567890 | Buy groceries | 2023-01-01 12:00:00 | pending | user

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
            f"[Reminder] Reminder file not found. Creating new file at {REMINDER_FILE_PATH}\n")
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
            f"[Reminder] Reminder file not found. Creating new file at {REMINDER_FILE_PATH}\n")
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

    # Format:  - [ ] | ID | Task Description | Due DateTime (YYYY-MM-DD HH:MM:SS) | Status | agent_id
    """

    header = "# Reminders\n\n"
    body = "\n".join(
        [f"- [{'x' if reminder.checked else ' '}] | {reminder.id} | {reminder.task} | {reminder.due_str} | {reminder.agent_id} | {reminder.status.value}" for reminder in reminders])

    try:
        with open(REMINDER_FILE_PATH, "w") as f:
            f.write(header + body)
        return True
    except Exception as e:
        print(f"[Reminder] Error saving reminders to markdown: {e}\n")
        return False


def update_reminder(reminder_id: str, status: ReminderStatus | None = None, checked_state: bool | None = None) -> bool:
    """
    Updates the status or checked state of a reminder in the md file.

    Args:
        reminder_id: The ID of the reminder to update.
        new_status: The new status of the reminder. Can be "pending", "notified", "finished"
        new_checked_state: The new checked state of the reminder. Can be True or False

    Returns:
        bool: True if the reminder was updated, False otherwise.
    """
    reminders = get_reminders()
    updated = False

    if status is None and checked_state is None:
        raise ValueError("new_status or new_checked_state must be provided")

    for reminder in reminders:
        if reminder.id == reminder_id:
            reminder.status = status if status is not None else reminder.status
            reminder.checked = checked_state if checked_state is not None else reminder.checked
            updated = True
            break

    # Sort reminders by checked state and due date
    reminders.sort(key=lambda x: (x.checked, x.due_str))

    if updated:
        save_reminders_to_markdown(reminders)
    return updated


def add_reminder(task_description: str, due_datetime_str: str, agent_id: str) -> str:
    """
    Adds a reminder to the reminder file at the beginning of the list.
    Args:
        task_description: The description of the reminder.
        due_datetime_str: The due date and time of the reminder in the format "YYYY-MM-DD HH:MM"
        agent_id: The ID of the agent who will receive the reminder

    Returns:
        str: The ID of the new reminder
    """
    # Format the due datetime to include seconds
    try:
        due_dt = datetime.datetime.strptime(
            due_datetime_str, "%Y-%m-%d %H:%M:%S")
        due_datetime_str = due_dt.strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        # If already in the correct format or invalid, use as is
        pass

    reminders = get_reminders()
    new_reminder = Reminder(
        id=datetime.datetime.now().strftime("%Y%m%d%H%M%S"),
        task=task_description,
        due_str=due_datetime_str,
        agent_id=agent_id,
        status=ReminderStatus.PENDING
    )

    # Insert at the beginning instead of appending
    reminders.insert(0, new_reminder)
    save_reminders_to_markdown(reminders)
    print(
        f"[Reminder] Created '{task_description}' with ID {new_reminder.id}\n")

    return new_reminder.id


def parse_reminder_notification(reminder: Reminder) -> WebSocketMessage:
    """
    Parses a reminder into a message record.
    """
    notification = f"""
{'*' * 40}
🔔 REMINDER 🔔
Task: {reminder.task}
Due: {reminder.due_str}
{'*' * 40}
"""
    return WebSocketMessage(
        type="system",
        sender="system",
        content=notification,
        timestamp=datetime.datetime.now().isoformat(),
    )


def parse_reminder_message(reminder: Reminder) -> MessageRecord:
    """
    Parses a reminder into a message record.
    """
    message = f"Reminder is due: {reminder.task} due at {reminder.due_str}"
    print(f"[Reminder] {message}\n")
    return MessageRecord(
        sender="system",
        message=message,
        timestamp=datetime.datetime.now().isoformat(),
        receivers=[reminder.agent_id]
    )


class ReminderFileHandler(FileSystemEventHandler):
    """Handler for file system events on the reminder file."""

    def __init__(self, callback, loop):
        self.callback = callback
        self.last_modified = 0
        self.loop = loop

    def on_modified(self, event):
        # Check if the modified file is the reminder file
        if event.src_path == os.path.abspath(REMINDER_FILE_PATH):
            # Avoid duplicate events by checking time difference
            current_time = time.time()
            if current_time - self.last_modified > 0.5:  # Debounce by half a second
                self.last_modified = current_time
                if REMINDER_DEBUG:
                    print(
                        f"[Reminder] Reminder file changed, Updating reminders...\n")
                # Use call_soon_threadsafe to schedule the callback in the event loop
                self.loop.call_soon_threadsafe(
                    lambda: asyncio.create_task(self.callback()))


class ReminderService:
    def __init__(self, chat_server: ChatServer | None = None):
        self._stop_event: asyncio.Event = asyncio.Event()
        self._lock = asyncio.Lock()
        self._observer = None
        self._file_handler = None
        self.chat_server = chat_server

    async def push_notification(self, reminder: Reminder):
        if self.chat_server is not None:
            notification = parse_reminder_notification(reminder)
            await self.chat_server.ws_server.broadcast(notification)
            message = parse_reminder_message(reminder)
            await self.chat_server.chat_service.send_to_chat(message)
            update_reminder(reminder.id, ReminderStatus.NOTIFIED)
        else:
            print(f"[Reminder] No chat server found\n")

    def start(self):
        """Start monitoring all pending reminders."""
        self._stop_event.clear()
        asyncio.create_task(self.load_active_reminders())

        # Set up file watcher
        self._set_up_file_watcher()

    def stop(self):
        """Stop all reminder monitoring tasks."""
        self._stop_event.set()

        # Stop the file watcher
        if self._observer:
            self._observer.stop()
            self._observer.join()
            self._observer = None
        if REMINDER_DEBUG:
            print("Reminder monitor stopped.")

    def _set_up_file_watcher(self):
        if REMINDER_DEBUG:
            print("[Reminder] Setting up file watcher\n")
        self._file_handler = ReminderFileHandler(
            self.sync_reminders, asyncio.get_event_loop())
        self._observer = Observer()
        self._observer.schedule(self._file_handler, os.path.dirname(
            os.path.abspath(REMINDER_FILE_PATH)), recursive=False)
        self._observer.start()
        if REMINDER_DEBUG:
            print(f"[Reminder] Watching for changes to {REMINDER_FILE_PATH}\n")

    async def load_active_reminders(self):
        """Load active reminders from the markdown file and create tasks for each."""
        async with self._lock:
            reminders = get_reminders()
            for reminder in reminders:
                if reminder.status == ReminderStatus.PENDING and not reminder.checked:
                    await self._monitor_reminder(reminder)

    async def add_active_reminder(self, reminder):
        """Create an async task for a specific reminder."""
        if reminder.status == ReminderStatus.PENDING and not reminder.checked:
            asyncio.create_task(self._monitor_reminder(reminder))
            if REMINDER_DEBUG:
                print(
                    f"[Reminder] Added active reminder: {reminder.task} (Due: {reminder.due_str})\n")

    async def _monitor_reminder(self, reminder):
        """Monitor a specific reminder until it's due or cancelled."""
        try:
            due_time = datetime.datetime.strptime(
                reminder.due_str, "%Y-%m-%d %H:%M")

            # Calculate time to wait until the reminder is due
            now = datetime.datetime.now()
            if now >= due_time:
                # Reminder is already due, notify immediately
                await self.push_notification(reminder)
                return

            # Wait until the reminder is due
            wait_seconds = (due_time - now).total_seconds()
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=wait_seconds)
                if self._stop_event.is_set():
                    return  # Monitor was stopped
            except asyncio.TimeoutError:
                # Timeout means it's time for the reminder
                # Double check if reminder still exists and is pending
                current_reminders = get_reminders()
                current_reminder = next(
                    (r for r in current_reminders if r.id == reminder.id), None)
                if current_reminder and current_reminder.status == ReminderStatus.PENDING:
                    await self.push_notification(reminder)

        except ValueError:
            if REMINDER_DEBUG:
                print(
                    f"[Reminder] Error parsing values for reminder: {reminder.task}\n")
        except Exception as e:
            if REMINDER_DEBUG:
                print(
                    f"[Reminder] Error monitoring reminder {reminder.id}: {e}\n")

    async def sync_reminders(self):
        """Sync active reminders based on current reminders in the file."""
        async with self._lock:
            reminders = get_reminders()
            for reminder in reminders:
                if reminder.status == ReminderStatus.PENDING and not reminder.checked:
                    if REMINDER_DEBUG:
                        print(
                            f"[Reminder] Adding active reminder: {reminder.task}\n")
                    await self.add_active_reminder(reminder)


def list_reminders():
    """Display all reminders in a formatted way."""
    reminders = get_reminders()
    if not reminders:
        print("\n[Reminder] No reminders found.\n")
        return

    print("\n[Reminder] Current Reminders:\n")
    print("[Reminder] " + "-" * 80 + "\n")
    print("[Reminder] " +
          f"{'ID':<10} {'Status':<10} {'Due Date':<20} {'Task':<30}" + "\n")
    print("[Reminder] " + "-" * 80 + "\n")

    for reminder in reminders:
        status_icon = {
            ReminderStatus.PENDING: "⏳",
            ReminderStatus.NOTIFIED: "🔔",
            ReminderStatus.FINISHED: "✅",
            ReminderStatus.CANCELLED: "❌"
        }.get(reminder.status, "?")

        print(
            f"[Reminder] {reminder.id:<10} {status_icon:<10} {reminder.due_str:<20} {reminder.task:<30}\n")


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


def print_help() -> None:
    """Print the available commands"""
    help_text = """
Reminder System Commands:
  add <task> [due_datetime]
      - Add a new reminder
      - due_datetime format: YYYY-MM-DD HH:MM
  list
      - List all reminders
  finish <id>
      - Mark a reminder as finished
  cancel <id>
      - Mark a reminder as cancelled
  exit
      - Exit the program
  help
      - Show this help message
"""
    print(help_text)


async def main():
    """Asynchronous function to handle user commands."""
    print("[Reminder] Starting Reminder Service...\n")
    print_help()

    # Start the reminder service
    reminder_service = ReminderService()
    reminder_service.start()

    while True:
        try:
            command = await asyncio.to_thread(input, "\nEnter command: ")
            command = command.strip()
            cmd, args = parse_command(command)

            if not cmd:
                continue

            if cmd == "add":
                task, due_datetime = parse_add_args(args)
                if not task:
                    print("[Reminder] Task description cannot be empty.\n")
                    continue
                if not due_datetime:
                    print(
                        "[Reminder] Due datetime is required in format YYYY-MM-DD HH:MM\n")
                    continue
                if add_reminder(task, due_datetime, "user"):
                    print("[Reminder] Reminder added successfully!\n")
                else:
                    print("[Reminder] Failed to add reminder.\n")

            elif cmd == "list":
                list_reminders()

            elif cmd == "finish":
                if not args:
                    print("[Reminder] Please provide a reminder ID\n")
                    continue
                if update_reminder(args, ReminderStatus.FINISHED, True):
                    print("[Reminder] Reminder marked as finished!\n")
                else:
                    print(
                        "[Reminder] Failed to update reminder. Make sure the ID is correct.\n")

            elif cmd == "cancel":
                if not args:
                    print("[Reminder] Please provide a reminder ID\n")
                    continue
                if update_reminder(args, ReminderStatus.CANCELLED, True):
                    print("[Reminder] Reminder cancelled!\n")
                else:
                    print(
                        "[Reminder] Failed to cancel reminder. Make sure the ID is correct.\n")

            elif cmd == "help":
                print_help()

            elif cmd == "exit":
                print("\n[Reminder] Shutting down Reminder Service...\n")
                reminder_service.stop()
                break

            else:
                print(f"[Reminder] Unknown command: {cmd}\n")
                print_help()

        except KeyboardInterrupt:
            print("\n[Reminder] Exiting Reminder System. Goodbye!\n")
            reminder_service.stop()
            break

        except Exception as e:
            print(f"[Reminder] Error: {str(e)}\n")


if __name__ == "__main__":
    asyncio.run(main())
