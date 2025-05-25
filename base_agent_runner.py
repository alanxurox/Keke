import asyncio
from base_agent import BaseAgent

async def run_base_agent():
    """
    Simple runner for the base agent.
    """
    agent = BaseAgent(
        name="Keke Base",
        instructions="You are a helpful assistant named Keke.",
        model="gpt-4.1-nano"
    )
    
    print("=== Keke Base Agent ===")
    print("Type 'exit' to quit")
    
    # Interactive chat loop
    while True:
        user_input = input("\nYou: ")
        if user_input.lower() in ["exit", "quit", "bye"]:
            print("Goodbye!")
            break
            
        # Process with the agent
        response = await agent.run(user_input)
        print(f"\nKeke: {response}")

if __name__ == "__main__":
    asyncio.run(run_base_agent()) 