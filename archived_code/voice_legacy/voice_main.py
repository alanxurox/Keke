import asyncio
import argparse
from voice_agent import VoiceAgent
from continuous_voice_agent import ContinuousVoiceAgent

async def run_voice_agent(mode="interactive", duration=60, model="gpt-4.1-nano", voice="nova"):
    """
    Run the voice agent in the specified mode.
    
    Args:
        mode (str): Mode to run the agent in ('interactive', 'continuous', or 'demo')
        duration (int): Duration to run in continuous mode (in seconds)
        model (str): OpenAI model to use
        voice (str): Voice ID to use for text-to-speech
    """
    base_instructions = """You are Keke, a helpful and friendly voice assistant.
    Keep your responses concise and conversational.
    You should respond in a friendly, helpful manner.
    If you don't know something, be honest about it.
    """
    
    if mode == "interactive":
        # Interactive mode: User presses Enter to speak
        agent = VoiceAgent(
            name="Keke Voice",
            instructions=base_instructions,
            model=model,
            voice_id=voice
        )
        
        print("=== Keke Voice Assistant (Interactive Mode) ===")
        print("Press Enter to start recording your question, then press Enter again to stop recording.")
        print("The assistant will respond with voice and text.")
        print("Type 'exit' to quit the demo.")
        
        while True:
            # Option to use text input instead of voice
            text_input = input("\nDo you want to type your message instead? (y/n, default: n): ")
            
            if text_input.lower() == 'y':
                message = input("Type your message: ")
                if message.lower() == 'exit':
                    break
                    
                # Process with the agent
                response = await agent.run(message)
                
                # Convert response to speech
                print(f"\nKeke: {response}")
                agent.text_to_speech(response)
            else:
                # Use voice input
                print("\nListening...")
                
                # Get user input via speech, process it, and play the response
                response = await agent.voice_run()
                
                # Option to exit
                exit_check = input("\nType 'exit' to quit or press Enter to continue: ")
                if exit_check.lower() == 'exit':
                    break
        
    elif mode == "continuous":
        # Continuous mode: Uses wake word detection
        agent = ContinuousVoiceAgent(
            name="Keke Voice",
            instructions=base_instructions,
            model=model,
            voice_id=voice,
            wake_word="hey keke"
        )
        
        print("=== Keke Voice Assistant (Continuous Mode) ===")
        print(f"Say 'hey keke' to activate the assistant.")
        print(f"Running for {duration} seconds.")
        
        await agent.voice_interaction(duration=duration)
        
    elif mode == "demo":
        # Demo mode: Runs through a scripted demo
        agent = VoiceAgent(
            name="Keke Voice",
            instructions=base_instructions,
            model=model,
            voice_id=voice
        )
        
        print("=== Keke Voice Assistant (Demo Mode) ===")
        print("This is a demonstration of the Keke Voice Assistant.")
        
        # Use text input for the demo
        demo_messages = [
            "Hello, who are you?",
            "What can you help me with?",
            "Tell me a short joke"
        ]
        
        for message in demo_messages:
            print(f"\nDemo query: {message}")
            response = await agent.run(message)
            print(f"Keke: {response}")
            agent.text_to_speech(response)
            await asyncio.sleep(1)  # Pause between demo messages
    
    else:
        print(f"Unknown mode: {mode}")
        return
    
    print("\nThank you for using Keke Voice Assistant!")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Keke Voice Assistant")
    parser.add_argument(
        "--mode", 
        type=str, 
        default="interactive", 
        choices=["interactive", "continuous", "demo"],
        help="Mode to run the assistant in"
    )
    parser.add_argument(
        "--duration", 
        type=int, 
        default=60, 
        help="Duration to run in continuous mode (in seconds)"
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
    
    asyncio.run(run_voice_agent(
        mode=args.mode,
        duration=args.duration,
        model=args.model,
        voice=args.voice
    )) 