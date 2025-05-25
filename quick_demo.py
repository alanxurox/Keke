import asyncio
import time
import json
import os
from memory_ambient_agent import MemoryAmbientAgent
from apple_ambient_agent import AppleAmbientAgent

async def quick_demo(duration=10, use_apple=False):
    """
    Very quick demo of ambient voice detection (5-10 seconds only)
    """
    print(f"=== Quick Ambient Voice Demo ({duration} seconds) ===")
    print("Speak normally - your audio levels should be visible in real-time")
    
    # Create memory file path
    memory_file = "quick_demo_memory.json"
    transcript_file = "quick_demo_transcript.json"
    
    # Initialize transcript storage
    transcripts = []
    if os.path.exists(transcript_file):
        try:
            with open(transcript_file, 'r') as f:
                transcripts = json.load(f)
        except:
            transcripts = []
    
    # Create the appropriate agent
    if use_apple:
        agent = AppleAmbientAgent(
            name="Quick Demo",
            instructions="You are a demo agent for testing ambient voice",
            model="gpt-4.1-nano",
            vad_threshold=0.01,  # Extra low threshold to detect any sound
            memory_file=memory_file
        )
        agent.text_to_speech("Starting quick demo")
    else:
        agent = MemoryAmbientAgent(
            name="Quick Demo",
            instructions="You are a demo agent for testing ambient voice",
            model="gpt-4.1-nano",
            vad_threshold=0.01,  # Extra low threshold to detect any sound
            memory_file=memory_file
        )
    
    # Patch the agent's speech-to-text method to save transcripts
    original_stt = agent.speech_to_text
    def patched_stt(audio_data):
        transcript = original_stt(audio_data)
        if transcript:
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            transcripts.append({"timestamp": timestamp, "text": transcript})
            # Save transcript immediately
            with open(transcript_file, 'w') as f:
                json.dump(transcripts, f, indent=2)
            print(f"\nSaved transcript: {transcript}")
        return transcript
    
    # Apply the patch
    agent.speech_to_text = patched_stt
    
    # Start listening
    agent.start_ambient_listening()
    
    try:
        # Run for short duration
        start = time.time()
        while time.time() - start < duration:
            await asyncio.sleep(1)
            
        # Process any pending extractions
        if agent.memory["pending_extraction"]:
            print("\nProcessing captured speech...")
            await agent._process_pending_extractions()
            
        # Show what was captured (processed extractions)
        print("\n=== Processed Content ===")
        for item in agent.memory["processed_transcriptions"]:
            print(f"- {item['transcription']}")
        
        # Show full transcripts
        print("\n=== Full Transcripts ===")
        for item in transcripts:
            print(f"[{item['timestamp']}] {item['text']}")
            
    finally:
        # Clean shutdown
        agent.stop_ambient_monitoring()
        
    print("\nDemo completed!")
    print(f"Full transcripts saved to: {transcript_file}")
    print(f"Processed memory saved to: {memory_file}")

if __name__ == "__main__":
    import sys
    
    # Default to 10 seconds, use --apple for Apple version
    duration = 10
    use_apple = "--apple" in sys.argv
    
    # Check for duration argument
    for arg in sys.argv:
        if arg.startswith("--duration="):
            try:
                duration = int(arg.split("=")[1])
            except:
                pass
    
    # Run the demo
    asyncio.run(quick_demo(duration=duration, use_apple=use_apple)) 