import datetime
from typing import List, Callable
from services.chat_service import MessageRecord, ChatService
from base_agent import BaseAgent
from services.reminder_service import get_reminders, update_reminder, add_reminder, ReminderService, ReminderStatus, Reminder
from agents import function_tool
import time
import asyncio
from agent_configs import ALICE_CONFIG, NEW_ALICE_CONFIG, BOB_CONFIG, SYSTEM_CONFIG, get_agent_config


async def demonstrate_hot_reload(chat: ChatService):
    """Demonstrate the hot-reload capabilities of the chat service."""
    print("\nDemonstrating hot-reload capabilities...")

    # Add initial agent using ADD command
    chat.add_agent(BaseAgent(**ALICE_CONFIG))
    await asyncio.sleep(2)

    # Send a test message
    chat.user_input(
        "hi, please ask the agent 'alice' to tell you what's her name")
    await asyncio.sleep(10)

    # Add bob using ADD command
    chat.add_agent(BaseAgent(**BOB_CONFIG))
    await asyncio.sleep(2)

    # Send another test message
    chat.user_input(
        "hi, please call the agent 'alice' and ask it what's her name")
    chat.user_input(
        "ask bob to greet everyone")
    await asyncio.sleep(10)

    # Reload alice with new config using RELOAD command
    chat.remove_agent("alice")
    chat.reload_agent(BaseAgent(**NEW_ALICE_CONFIG))
    await asyncio.sleep(2)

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
    system_config = get_agent_config("system")
    chat.add_agent(BaseAgent(**system_config))

    # Demonstrate hot-reload
    await demonstrate_hot_reload(chat)

    try:
        # Wait for the input task to complete (when user types 'exit')
        should_exit = await chat.should_stop
    finally:
        chat.stop()


if __name__ == "__main__":
    asyncio.run(main())
