import asyncio
from voice_agent import VoiceAgent

async def main():
    """
    Demo script for the voice agent.
    """
    # Create a voice agent
    agent = VoiceAgent(
        name="Keke Voice",
        instructions="""You are Keke, a helpful and friendly voice assistant.
        Keep your responses concise and conversational.
        You should respond in a friendly, helpful manner.
        If you don't know something, be honest about it.
        """,
        model="gpt-4.1-nano",  # You can change this to a different model if needed
        voice_id="nova"  # Options: alloy, echo, fable, onyx, nova, shimmer
    )
    
    print("Welcome to Keke Voice Assistant!")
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
    
    print("Thank you for using Keke Voice Assistant!")

if __name__ == "__main__":
    asyncio.run(main()) 