#!/usr/bin/env python3
"""
Voice Agent Demo

This demo showcases the new VoiceAgent that uses the service layer architecture.
The agent can handle voice conversations using speech-to-text and text-to-speech.
"""

import asyncio
from agents import VoiceAgent
from services import VoiceConfig


async def main():
    print("=== Voice Agent Demo ===")
    print("This demo showcases voice interaction capabilities using the service layer.")
    print()
    
    # Configure voice settings
    voice_config = VoiceConfig(
        voice_id="alloy",  # Options: alloy, echo, fable, onyx, nova, shimmer
        vad_threshold=0.3,
        silence_duration=1.5
    )
    
    # Create voice agent
    agent = VoiceAgent(
        name="Voice Assistant",
        instructions="You are a helpful voice assistant. Keep your responses concise and conversational. You help users with various tasks and questions.",
        model="gpt-4.1-nano",
        voice_config=voice_config
    )
    
    print("Voice agent created successfully!")
    print()
    
    # Demo options
    while True:
        print("Voice Demo Options:")
        print("1. Single voice interaction")
        print("2. Voice conversation (3 turns)")
        print("3. Continuous voice mode (with wake word)")
        print("4. Continuous voice mode (without wake word)")
        print("5. Exit")
        print()
        
        choice = input("Select an option (1-5): ").strip()
        
        try:
            if choice == "1":
                print("\n--- Single Voice Interaction ---")
                print("Speak your question or request...")
                response = await agent.voice_run()
                print(f"Agent responded with: {response}")
                print()
                
            elif choice == "2":
                print("\n--- Voice Conversation (3 turns) ---")
                await agent.voice_conversation(turns=3)
                print()
                
            elif choice == "3":
                print("\n--- Continuous Voice Mode (with wake word 'hey keke') ---")
                print("Say 'hey keke' followed by your request...")
                try:
                    agent.start_continuous_voice_mode(wake_word="hey keke")
                except KeyboardInterrupt:
                    print("\nContinuous mode stopped.")
                print()
                
            elif choice == "4":
                print("\n--- Continuous Voice Mode (always listening) ---")
                print("Speak at any time, the agent will respond...")
                try:
                    agent.start_continuous_voice_mode()
                except KeyboardInterrupt:
                    print("\nContinuous mode stopped.")
                print()
                
            elif choice == "5":
                print("Exiting voice demo...")
                break
                
            else:
                print("Invalid choice. Please select 1-5.")
                print()
                
        except KeyboardInterrupt:
            print("\nDemo interrupted by user.")
            break
        except Exception as e:
            print(f"Error: {e}")
            print()


if __name__ == "__main__":
    print("Starting Voice Agent Demo...")
    print("Make sure you have a working microphone and speakers/headphones.")
    print()
    
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nDemo stopped by user.")
    except Exception as e:
        print(f"Demo error: {e}")
    
    print("Voice demo completed.") 