from typing import List, Callable
import asyncio
from datetime import datetime
from base_agent import BaseAgent
from chat_service import ReminderService, MessageRecord, ChatService, ChatServer
from chat_service import demonstrate_agent_collaboration, demonstrate_hot_reload
from agent_configs import get_agent_config
from agent_tools import set_chat_service


async def main():
    # Create chat service and bridge
    chat = ChatService("AI Collaboration Room")
    server = ChatServer(chat)

    # Set up reminder service
    send_to_chat: Callable[[MessageRecord], bool] = chat.send_to_chat
    reminder_service = ReminderService(send_to_chat)
    set_chat_service(chat)
    reminder_service.start()

    # Start the server
    await server.start()

    # Load initial agents
    default_agents = ["system", "reminder_manager", "agent_manager"]
    for agent in default_agents:
        config = get_agent_config(agent)
        chat.add_agent(BaseAgent(**config))

    # Run demonstrations
    await demonstrate_agent_collaboration(server)
    # await demonstrate_hot_reload(server)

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
