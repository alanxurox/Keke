from typing import List, Callable
from base_agent import BaseAgent
from services.reminder_service import ReminderService
from services.chat_service import MessageRecord, ChatService
import asyncio
from agent_configs import get_agent_config
from agent_tools import set_chat_service


async def demonstrate_agent_collaboration(chat: ChatService):
    """Demonstrate how system, reminder manager, and agent manager can collaborate."""
    print("\nDemonstrating agent collaboration...")
    print("Please open the system_reminders.md file to see the reminders of the agents.")

    # Add the three specialized agents
    system_config = get_agent_config("system")
    reminder_manager_config = get_agent_config("reminder_manager")
    agent_manager_config = get_agent_config("agent_manager")

    chat.add_agent(BaseAgent(**system_config))
    chat.add_agent(BaseAgent(**reminder_manager_config))
    chat.add_agent(BaseAgent(**agent_manager_config))
    await asyncio.sleep(2)

    # Test 1: User asks to create a reminder
    print("\nTest 1: Creating a reminder")
    chat.user_input("Please remind me to call John tomorrow at 2 PM")
    await asyncio.sleep(10)

    # Test 2: User asks to check reminders
    print("\nTest 2: Checking reminders")
    chat.user_input("Show me all my reminders")
    await asyncio.sleep(10)

    # Test 3: User asks to add a new agent
    print("\nTest 3: Adding a new agent")
    chat.user_input("Can you add a new agent called Bob?")
    await asyncio.sleep(10)

    # Test 4: User asks to check active agents
    print("\nTest 4: Checking active agents")
    chat.user_input("Which agents are currently active?")
    await asyncio.sleep(10)

    # Test 5: User asks to mark a reminder as complete
    print("\nTest 5: Completing a reminder")
    chat.user_input("Please mark my reminder to call John as complete")
    await asyncio.sleep(10)

    # Test 6: Complex request requiring multiple agents
    print("\nTest 6: Complex request")
    chat.user_input(
        "I need to schedule a meeting with Bob tomorrow at 3 PM and make sure he's available")
    await asyncio.sleep(15)


async def demonstrate_hot_reload(chat: ChatService):
    """Demonstrate the hot-reload capabilities of the chat service."""
    print("\nDemonstrating hot-reload capabilities...")

    # Add initial agent using ADD command
    alice_config = get_agent_config("alice")
    chat.add_agent(BaseAgent(**alice_config))
    await asyncio.sleep(2)

    # Send a test message
    chat.user_input(
        "hi, please ask the agent 'alice' to tell you what's her name")
    await asyncio.sleep(10)

    # Add bob using ADD command
    bob_config = get_agent_config("bob")
    chat.add_agent(BaseAgent(**bob_config))
    await asyncio.sleep(2)

    # Send another test message
    chat.user_input(
        "hi, please call the agent 'alice' and ask it what's her name")
    chat.user_input(
        "ask bob to greet everyone")
    await asyncio.sleep(10)

    # Reload alice with new config using RELOAD command
    chat.remove_agent("alice")
    new_alice_config = get_agent_config("new_alice")
    await chat.reload_agent(BaseAgent(**new_alice_config))
    await asyncio.sleep(2)

    chat.user_input(
        "hi, please call the agent 'new alice' and ask it what's her name")
    await asyncio.sleep(10)


async def main():
    chat = ChatService("AI Collaboration Room")
    chat.chat_logging = True
    chat.start()

    send_to_chat: Callable[[MessageRecord], bool] = chat.send_to_chat
    reminder_service = ReminderService(send_to_chat)
    # Set the chat service using the function from agent_tools
    set_chat_service(chat)
    reminder_service.start()

    # Create initial system agent
    system_config = get_agent_config("system")
    chat.add_agent(BaseAgent(**system_config))

    # Demonstrate agent collaboration
    await demonstrate_agent_collaboration(chat)

    # Demonstrate hot-reload
    # await demonstrate_hot_reload(chat)

    try:
        # Wait for the input task to complete (when user types 'exit')
        should_exit = await chat.should_stop
    finally:
        chat.stop()


if __name__ == "__main__":
    asyncio.run(main())
