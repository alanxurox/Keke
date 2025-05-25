import asyncio
import argparse
import time
from memory_ambient_agent import MemoryAmbientAgent
import threading

async def run_ambient_demo(duration=300, model="gpt-4.1-nano", query=None):
    """
    Run a demonstration of the ambient memory agent.
    
    Args:
        duration (int): Duration to run the demo in seconds
        model (str): OpenAI model to use
        query (str): Optional query to run against the knowledge base at the end
    """
    base_instructions = """You are Keke, an ambient knowledge assistant.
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
    
    print("=== Keke Ambient Knowledge Assistant ===")
    print("This agent runs silently in the background, listening to conversations")
    print("and automatically extracting important information to build a knowledge base.")
    print(f"Running for {duration} seconds...")
    
    # Create the ambient memory agent
    agent = MemoryAmbientAgent(
        name="Keke Ambient",
        instructions=base_instructions,
        model=model,
        memory_file="keke_ambient_memory.json",
        knowledge_base_dir="knowledge_base/Ambient",
        auto_save_memory=True,
        memory_interval=30  # Process memory every 30 seconds
    )
    
    try:
        # Start ambient monitoring in a non-blocking way
        agent.start_ambient_listening()
        agent.should_process = True
        
        # Use a separate thread for background processing
        bg_thread = threading.Thread(
            target=lambda: asyncio.run(background_processing(agent, interval=30))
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
        
        # Clean shutdown
        agent.stop_ambient_monitoring()
        
    except KeyboardInterrupt:
        print("\nInterrupted by user. Stopping ambient monitoring...")
        agent.stop_ambient_monitoring()
    
    print("\nAmbient monitoring session completed.")
    print("The knowledge has been saved to 'keke_ambient_memory.json'")
    print("You can query this knowledge base anytime using the query feature.")

async def background_processing(agent, interval=30):
    """Background task to process memory periodically"""
    while agent.should_process:
        # Process any pending extractions
        if agent.memory["pending_extraction"]:
            await agent._process_pending_extractions()
        
        # Wait for the next interval
        await asyncio.sleep(interval)

async def query_knowledge_base(query, memory_file="keke_ambient_memory.json"):
    """
    Query the knowledge base without starting ambient listening.
    
    Args:
        query (str): The query to run against the knowledge base
        memory_file (str): Path to the memory file
    """
    # Create a temporary agent to query the knowledge base
    agent = MemoryAmbientAgent(
        name="Keke Query",
        instructions="You are a knowledge base query assistant.",
        model="gpt-4.1-nano",
        memory_file=memory_file,
        knowledge_base_dir="knowledge_base/Ambient",
        auto_save_memory=False
    )
    
    # Query the knowledge base
    print(f"Querying knowledge base: '{query}'")
    result = await agent.query_knowledge(query)
    
    # Display the answer
    print(f"\nAnswer: {result['answer']}")
    
    # Show knowledge stats
    agent.show_knowledge_stats()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Keke Ambient Knowledge Assistant")
    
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
        default="keke_ambient_memory.json", 
        help="Path to the memory file"
    )
    
    args = parser.parse_args()
    
    if args.command == "listen":
        asyncio.run(run_ambient_demo(
            duration=args.duration,
            model=args.model,
            query=args.query
        ))
    elif args.command == "query":
        asyncio.run(query_knowledge_base(
            query=args.query_text,
            memory_file=args.memory_file
        ))
    else:
        # Default to listen mode
        asyncio.run(run_ambient_demo()) 