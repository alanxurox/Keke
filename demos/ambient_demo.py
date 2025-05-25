#!/usr/bin/env python3
"""
Ambient Agent Demo

This demo showcases the new AmbientAgent that passively listens to conversations
and automatically extracts and stores important information using the service layer.
"""

import asyncio
import json
from agents import AmbientAgent
from services import VoiceConfig, MemoryConfig, VectorStoreConfig


async def main():
    print("=== Ambient Agent Demo ===")
    print("This demo showcases ambient conversation monitoring and knowledge extraction.")
    print()
    
    # Configure services
    voice_config = VoiceConfig(
        vad_threshold=0.2,
        silence_duration=2.0
    )
    
    memory_config = MemoryConfig(
        memory_file="ambient_demo_memory.json",
        auto_save=True,
        processing_interval=30  # Process every 30 seconds
    )
    
    vector_config = VectorStoreConfig(
        store_directory="knowledge_base/ambient_demo"
    )
    
    # Create ambient agent
    agent = AmbientAgent(
        name="Ambient Monitor",
        instructions="You are an ambient agent that analyzes conversations to extract important information about people, topics, events, and relationships. Focus on extracting factual information and key insights.",
        model="gpt-4.1-nano",
        voice_config=voice_config,
        memory_config=memory_config,
        vector_config=vector_config,
        passive_mode=True
    )
    
    print("Ambient agent created successfully!")
    print()
    
    # Demo options
    while True:
        print("Ambient Demo Options:")
        print("1. Start ambient monitoring (30 seconds)")
        print("2. Start ambient monitoring (indefinite)")
        print("3. Query knowledge base")
        print("4. Show knowledge statistics")
        print("5. Export knowledge")
        print("6. Exit")
        print()
        
        choice = input("Select an option (1-6): ").strip()
        
        try:
            if choice == "1":
                print("\n--- Ambient Monitoring (30 seconds) ---")
                print("The agent will listen to conversations for 30 seconds...")
                print("Have a conversation or play audio near the microphone.")
                print()
                agent.start_ambient_monitoring(duration=30)
                print("30-second monitoring session completed.")
                print()
                
            elif choice == "2":
                print("\n--- Ambient Monitoring (Indefinite) ---")
                print("The agent will listen to conversations indefinitely...")
                print("Press Ctrl+C to stop monitoring.")
                print()
                try:
                    agent.start_ambient_monitoring()
                except KeyboardInterrupt:
                    print("\nMonitoring stopped by user.")
                print()
                
            elif choice == "3":
                print("\n--- Query Knowledge Base ---")
                query = input("Enter your query: ").strip()
                if query:
                    print("Searching knowledge base...")
                    results = await agent.query_knowledge(query)
                    
                    print(f"\nResults for '{query}':")
                    print("-" * 50)
                    
                    # Display memory search results
                    memory_results = results["memory_search"]
                    if any(memory_results.values()):
                        print("Memory Search Results:")
                        for category, items in memory_results.items():
                            if items:
                                print(f"  {category.capitalize()}: {len(items)} items")
                                for key, value in list(items.items())[:3]:  # Show first 3
                                    print(f"    - {key}")
                    
                    # Display vector search results
                    vector_results = results["vector_search"]
                    if vector_results:
                        print(f"\nSemantic Search Results ({len(vector_results)} items):")
                        for i, result in enumerate(vector_results[:3], 1):  # Show top 3
                            print(f"  {i}. Score: {result['score']:.3f}")
                            print(f"     Summary: {result['metadata'].get('summary', 'N/A')}")
                            print(f"     Content: {result['content'][:100]}...")
                    
                    if not any(memory_results.values()) and not vector_results:
                        print("No results found. Try starting ambient monitoring first.")
                else:
                    print("No query entered.")
                print()
                
            elif choice == "4":
                print("\n--- Knowledge Statistics ---")
                stats = agent.get_knowledge_stats()
                
                print("Memory Statistics:")
                for category, count in stats["memory"].items():
                    print(f"  {category.replace('_', ' ').title()}: {count}")
                
                print(f"\nVector Store Documents: {stats['vector_documents']}")
                print(f"Total Knowledge Items: {stats['total_knowledge_items']}")
                print()
                
            elif choice == "5":
                print("\n--- Export Knowledge ---")
                try:
                    exported = agent.export_knowledge()
                    filename = f"ambient_knowledge_export.json"
                    
                    with open(filename, 'w') as f:
                        f.write(exported)
                    
                    print(f"Knowledge exported to {filename}")
                except Exception as e:
                    print(f"Error exporting knowledge: {e}")
                print()
                
            elif choice == "6":
                print("Saving knowledge and exiting...")
                agent.save_knowledge()
                break
                
            else:
                print("Invalid choice. Please select 1-6.")
                print()
                
        except KeyboardInterrupt:
            print("\nDemo interrupted by user.")
            break
        except Exception as e:
            print(f"Error: {e}")
            print()


if __name__ == "__main__":
    print("Starting Ambient Agent Demo...")
    print("This agent will passively listen to conversations and extract knowledge.")
    print("Make sure you have a working microphone.")
    print()
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nDemo stopped by user.")
    except Exception as e:
        print(f"Demo error: {e}")
    
    print("Ambient demo completed.") 