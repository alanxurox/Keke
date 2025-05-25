import asyncio
import argparse
import time
import threading
import subprocess
from apple_ambient_agent import AppleAmbientAgent

async def run_apple_ambient_demo(duration=300, model="gpt-4.1-nano", query=None, voice="Daniel"):
    """
    Run a demonstration of the Apple-based ambient memory agent.
    
    Args:
        duration (int): Duration to run the demo in seconds
        model (str): OpenAI model to use for processing
        query (str): Optional query to run against the knowledge base at the end
        voice (str): Apple voice to use for speech
    """
    # Get available voices from macOS
    try:
        result = subprocess.run(["say", "-v", "?"], capture_output=True, text=True)
        voices = result.stdout.strip().split('\n')
        available_voices = [line.split()[0] for line in voices]
        print("Available Apple voices:")
        for i, v in enumerate(available_voices[:10]):  # Show only first 10
            print(f"  - {v}")
        if voice not in available_voices:
            voice = "Daniel"  # Default fallback
            print(f"Selected voice not available, using {voice}")
    except Exception as e:
        print(f"Could not get voice list: {e}")
    
    base_instructions = """You are Keke, an ambient knowledge assistant using Apple's speech APIs.
    You work silently in the background, listening to conversations and automatically
    extracting important information without interrupting the natural flow of conversation.
    
    You should identify:
    - People mentioned and their characteristics
    - Organizations and places
    - Key topics being discussed
    - Important dates or events
    - Relationships between entities
    - Projects or tasks mentioned
    
    Be thorough but concise in your extraction of information.
    """
    
    print("=== Keke Apple Ambient Knowledge Assistant ===")
    print("This agent runs silently in the background, listening to conversations")
    print("and automatically extracting important information to build a knowledge base.")
    print("This version uses Apple's native speech APIs for better performance.")
    print(f"Running for {duration} seconds with voice: {voice}")
    
    # Create the ambient memory agent
    agent = AppleAmbientAgent(
        name="Keke Apple Ambient",
        instructions=base_instructions,
        model=model,
        voice_id=voice,
        memory_file="apple_ambient_memory.json",
        knowledge_base_dir="knowledge_base/Apple",
        auto_save_memory=True,
        vad_threshold=0.05,  # Very low threshold for better sensitivity
        memory_interval=20  # Process memory more frequently
    )
    
    # Play a welcome message using Apple's TTS
    agent.text_to_speech("Ambient listening started. I'm now listening in the background.")
    
    try:
        # Start ambient monitoring in a non-blocking way
        agent.start_ambient_listening()
        agent.should_process = True
        
        # Use a separate thread for background processing
        bg_thread = threading.Thread(
            target=lambda: asyncio.run(background_processing(agent, interval=20))
        )
        bg_thread.daemon = True
        bg_thread.start()
        
        # Display periodic stats
        start_time = time.time()
        end_time = start_time + duration
        
        while time.time() < end_time:
            # Show stats every minute
            await asyncio.sleep(60)
            agent.show_knowledge_stats()
            
            remaining = int(end_time - time.time())
            if remaining > 0:
                print(f"\nContinuing to listen... {remaining} seconds remaining")
                # Provide audio feedback
                if remaining % 120 == 0:  # Every 2 minutes
                    agent.text_to_speech(f"Still listening. {remaining // 60} minutes remaining.")
        
        # Process any remaining extractions
        if agent.memory["pending_extraction"]:
            await agent._process_pending_extractions()
        
        # Final knowledge stats
        print("\n=== Final Knowledge Base Statistics ===")
        agent.show_knowledge_stats()
        
        # If a query was provided, run it against the knowledge base
        if query:
            print(f"\n=== Querying Knowledge Base: '{query}' ===")
            result = await agent.query_knowledge(query)
            print(f"Answer: {result['answer']}")
            # Speak the answer
            agent.text_to_speech(result['answer'])
        
        # Clean shutdown
        agent.stop_ambient_monitoring()
        
    except KeyboardInterrupt:
        print("\nInterrupted by user. Stopping ambient monitoring...")
        agent.stop_ambient_monitoring()
    
    # Farewell message
    agent.text_to_speech("Ambient monitoring session completed.")
    
    print("\nAmbient monitoring session completed.")
    print("The knowledge has been saved to 'apple_ambient_memory.json'")
    print("You can query this knowledge base anytime using the query feature.")

async def background_processing(agent, interval=20):
    """Background task to process memory periodically"""
    while agent.should_process:
        # Process any pending extractions
        if agent.memory["pending_extraction"]:
            await agent._process_pending_extractions()
        
        # Wait for the next interval
        await asyncio.sleep(interval)

async def query_apple_knowledge_base(query, memory_file="apple_ambient_memory.json", voice="Daniel"):
    """
    Query the knowledge base without starting ambient listening.
    
    Args:
        query (str): The query to run against the knowledge base
        memory_file (str): Path to the memory file
        voice (str): Apple voice to use for speech
    """
    # Create a temporary agent to query the knowledge base
    agent = AppleAmbientAgent(
        name="Keke Query",
        instructions="You are a knowledge base query assistant.",
        model="gpt-4.1-nano",
        memory_file=memory_file,
        voice_id=voice,
        knowledge_base_dir="knowledge_base/Apple",
        auto_save_memory=False
    )
    
    # Query the knowledge base
    print(f"Querying knowledge base: '{query}'")
    result = await agent.query_knowledge(query)
    
    # Display the answer
    print(f"\nAnswer: {result['answer']}")
    
    # Speak the answer
    agent.text_to_speech(result['answer'])
    
    # Show knowledge stats
    agent.show_knowledge_stats()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Keke Apple Ambient Knowledge Assistant")
    
    subparsers = parser.add_subparsers(dest="command", help="Command to run")
    
    # Listen command
    listen_parser = subparsers.add_parser("listen", help="Start ambient listening")
    listen_parser.add_argument(
        "--duration", 
        type=int, 
        default=300, 
        help="Duration to run ambient listening (in seconds)"
    )
    listen_parser.add_argument(
        "--model", 
        type=str, 
        default="gpt-4.1-nano", 
        help="OpenAI model to use"
    )
    listen_parser.add_argument(
        "--voice",
        type=str,
        default="Daniel",
        help="Apple voice to use (e.g., Daniel, Samantha, Karen, etc.)"
    )
    listen_parser.add_argument(
        "--query", 
        type=str, 
        help="Optional query to run against the knowledge base at the end"
    )
    
    # Query command
    query_parser = subparsers.add_parser("query", help="Query the knowledge base")
    query_parser.add_argument(
        "query_text", 
        type=str, 
        help="Query to run against the knowledge base"
    )
    query_parser.add_argument(
        "--memory-file", 
        type=str, 
        default="apple_ambient_memory.json", 
        help="Path to the memory file"
    )
    query_parser.add_argument(
        "--voice",
        type=str,
        default="Daniel",
        help="Apple voice to use (e.g., Daniel, Samantha, Karen, etc.)"
    )
    
    args = parser.parse_args()
    
    if args.command == "listen":
        asyncio.run(run_apple_ambient_demo(
            duration=args.duration,
            model=args.model,
            query=args.query,
            voice=args.voice
        ))
    elif args.command == "query":
        asyncio.run(query_apple_knowledge_base(
            query=args.query_text,
            memory_file=args.memory_file,
            voice=args.voice
        ))
    else:
        # Default to listen mode
        asyncio.run(run_apple_ambient_demo()) 