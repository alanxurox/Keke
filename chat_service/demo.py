"""
Demonstration functions for the chat service.
"""

import asyncio
from datetime import datetime
from websocket import WebSocketMessage
from chat_service import ChatService
from agent_configs import get_agent_config


async def demonstrate_agent_collaboration(server: ChatService):
    """Demonstrate how system, reminder manager, and agent manager can collaborate."""
    print("\nDemonstrating agent collaboration...")
    print("Please open the system_reminders.md file to see the reminders of the agents.")

    # Test 1: User asks to create a reminder
    print("\nTest 1: Creating a reminder")
    await server.handle_chat_message(WebSocketMessage(
        type="chat",
        sender="user",
        content="Please remind me to call John tomorrow at 2 PM",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(10)

    # Test 2: User asks to check reminders
    print("\nTest 2: Checking reminders")
    await server.handle_chat_message(WebSocketMessage(
        type="chat",
        sender="user",
        content="Show me all my reminders",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(10)

    # Test 3: User asks to add a new agent
    print("\nTest 3: Adding a new agent")
    await server.handle_chat_message(WebSocketMessage(
        type="chat",
        sender="user",
        content="Can you add a new agent called Bob?",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(10)

    # Test 4: User asks to check active agents
    print("\nTest 4: Checking active agents")
    await server.handle_command(WebSocketMessage(
        type="command",
        sender="user",
        content="AGENTS",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(10)

    # Test 5: User asks to mark a reminder as complete
    print("\nTest 5: Completing a reminder")
    await server.handle_chat_message(WebSocketMessage(
        type="chat",
        sender="user",
        content="Please mark my reminder to call John as complete",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(10)

    # Test 6: Complex request requiring multiple agents
    print("\nTest 6: Complex request")
    await server.handle_chat_message(WebSocketMessage(
        type="chat",
        sender="user",
        content="I need to schedule a meeting with Bob tomorrow at 3 PM and make sure he's available",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(15)


async def demonstrate_hot_reload(server: ChatService):
    """Demonstrate the hot-reload capabilities of the chat service."""
    print("\nDemonstrating hot-reload capabilities...")

    # Add initial agent using ADD command
    alice_config = get_agent_config("alice")
    await server.handle_command(WebSocketMessage(
        type="command",
        sender="user",
        content=f"ADD {alice_config['name']}",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(2)

    # Send a test message
    await server.handle_chat_message(WebSocketMessage(
        type="chat",
        sender="user",
        content="hi, please ask the agent 'alice' to tell you what's her name",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(10)

    # Add bob using ADD command
    bob_config = get_agent_config("bob")
    await server.handle_command(WebSocketMessage(
        type="command",
        sender="user",
        content=f"ADD {bob_config['name']}",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(2)

    # Send another test message
    await server.handle_chat_message(WebSocketMessage(
        type="chat",
        sender="user",
        content="hi, please call the agent 'alice' and ask it what's her name",
        timestamp=datetime.now().isoformat()
    ))
    await server.handle_chat_message(WebSocketMessage(
        type="chat",
        sender="user",
        content="ask bob to greet everyone",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(10)

    # Reload alice with new config using RELOAD command
    await server.handle_command(WebSocketMessage(
        type="command",
        sender="user",
        content="RELOAD new_alice",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(2)

    await server.handle_chat_message(WebSocketMessage(
        type="chat",
        sender="user",
        content="hi, please call the agent 'new alice' and ask it what's her name",
        timestamp=datetime.now().isoformat()
    ))
    await asyncio.sleep(10)
