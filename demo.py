import asyncio
from base_agent import BaseAgent
from chat_service import ReminderService, ChatService, ChatServer
from chat_service import demo_agent_collaboration, demo_hot_reload
from agent_configs import get_agent_config
from agent_tools import set_chat_service


async def main():
    # Create chat server
    server = ChatServer()
    chat = server.chat_service

    # Set chat service for agents
    set_chat_service(chat)

    # Set up reminder service
    reminder = ReminderService(server)
    reminder.start()

    # Start the server
    await server.start()

    # Load initial agents
    default_agents = ["system", "reminder_manager", "agent_manager"]
    for agent in default_agents:
        config = get_agent_config(agent)
        chat.add_agent(BaseAgent(**config))

    # Run demonstrations
    await demo_agent_collaboration(server)
    # await demo_hot_reload(server)

    try:
        # Keep the program running until interrupted
        while True:
            await asyncio.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        await server.stop()
        chat.stop()


if __name__ == "__main__":
    asyncio.run(main())
