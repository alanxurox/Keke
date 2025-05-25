import asyncio
import argparse
from memory_voice_agent import MemoryVoiceAgent

async def run_memory_voice_demo(duration=300, mode="interactive", model="gpt-4.1-nano", voice="nova"):
    """
    Run a demonstration of the memory voice agent.
    
    Args:
        duration (int): Duration to run the demo in seconds
        mode (str): Mode to run the demo in ('interactive' or 'demo')
        model (str): OpenAI model to use
        voice (str): Voice ID to use for text-to-speech
    """
    base_instructions = """You are Keke, a helpful and friendly voice assistant with memory capabilities.
    You can remember important information about the user and topics they care about.
    Keep your responses concise and conversational.
    If you notice preferences, important facts, or reminders, you should remember them.
    Be proactive about bringing up relevant information from your memory when appropriate.
    """
    
    # Create the memory-enabled voice agent
    agent = MemoryVoiceAgent(
        name="Keke Memory",
        instructions=base_instructions,
        model=model,
        voice_id=voice,
        wake_word="hey keke",
        memory_file="keke_memory.json",
        auto_save_memory=True
    )
    
    if mode == "interactive":
        # Interactive mode: User activates with wake word
        print("=== Keke Memory Assistant (Interactive Mode) ===")
        print(f"Say 'hey keke' to activate the assistant.")
        print(f"The assistant will remember important information across conversations.")
        print(f"Running for {duration} seconds. Press Ctrl+C to exit early.")
        
        try:
            # Start the memory-enabled voice interaction
            await agent.memory_voice_interaction(duration=duration)
        except KeyboardInterrupt:
            print("\nInterrupted by user.")
        
        # Show memory at the end
        agent.show_memory()
        
    elif mode == "demo":
        # Demo mode: Runs through scripted interactions
        print("=== Keke Memory Assistant (Demo Mode) ===")
        print("This is a demonstration of the Keke Memory Assistant.")
        
        # Show initial memory state
        print("\nInitial memory state:")
        agent.show_memory()
        
        # List of demo queries to simulate
        demo_queries = [
            "My name is Alex and I prefer dark mode in my apps",
            "I'm planning a trip to Japan next month",
            "Remind me to buy tickets for the concert next week",
            "What's my name and what do you know about me?",
            "Tell me about my upcoming trip"
        ]
        
        # Process each demo query
        for i, query in enumerate(demo_queries):
            print(f"\nDemo query {i+1}: {query}")
            
            # Process the query
            response = await agent.run(query)
            
            # Update memory with the conversation
            await agent._update_memory(query, response)
            
            # Show the response
            print(f"Keke: {response}")
            
            # Convert response to speech
            agent.text_to_speech(response)
            
            await asyncio.sleep(1)  # Pause between queries
        
        # Show final memory state
        print("\nFinal memory state after demo:")
        agent.show_memory()
    
    else:
        print(f"Unknown mode: {mode}")
    
    print("\nThank you for using Keke Memory Assistant!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Keke Memory Assistant Demo")
    parser.add_argument(
        "--mode", 
        type=str, 
        default="interactive", 
        choices=["interactive", "demo"],
        help="Mode to run the demo in"
    )
    parser.add_argument(
        "--duration", 
        type=int, 
        default=300, 
        help="Duration to run in interactive mode (in seconds)"
    )
    parser.add_argument(
        "--model", 
        type=str, 
        default="gpt-4.1-nano", 
        help="OpenAI model to use"
    )
    parser.add_argument(
        "--voice", 
        type=str, 
        default="nova", 
        choices=["alloy", "echo", "fable", "onyx", "nova", "shimmer"],
        help="Voice ID to use for text-to-speech"
    )
    
    args = parser.parse_args()
    
    asyncio.run(run_memory_voice_demo(
        duration=args.duration,
        mode=args.mode,
        model=args.model,
        voice=args.voice
    )) 