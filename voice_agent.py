import asyncio
import numpy as np
import sounddevice as sd
from typing import List, Optional
from base_agent import BaseAgent
from agents import TResponseInputItem, Tool
from utils.audio_utils import record_audio, play_beep, AudioPlayer

class VoiceAgent(BaseAgent):
    """
    A voice-enabled agent that extends BaseAgent with speech-to-text and text-to-speech capabilities.
    """
    def __init__(
        self, 
        name: str, 
        instructions: str, 
        model: str = "gpt-4.1-nano-mini", 
        output_type: type = None, 
        tools: List[Tool] = None,
        voice_id: str = "alloy"  # Default OpenAI voice
    ):
        super().__init__(
            name=name,
            instructions=instructions,
            model=model,
            output_type=output_type,
            tools=tools or []
        )
        self.voice_id = voice_id
        self._setup_voice_client()

    def _setup_voice_client(self):
        """Initialize OpenAI client for voice capabilities"""
        from openai import OpenAI
        self.voice_client = OpenAI()

    def speech_to_text(self) -> str:
        """
        Record audio from the microphone and convert it to text using OpenAI's Whisper model.
        
        Returns:
            str: Transcribed text from the recorded audio
        """
        print("Recording audio... Press Enter to stop.")
        audio_data = record_audio()
        
        # Convert audio data to the format expected by OpenAI
        audio_sample_rate = 24000
        
        # Save audio to a temporary file
        import tempfile
        import wave
        import os
        
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_filename = temp_file.name
            
        with wave.open(temp_filename, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit audio
            wf.setframerate(audio_sample_rate)
            wf.writeframes((audio_data * 32767).astype(np.int16).tobytes())
        
        try:
            # Use OpenAI's Whisper model for speech-to-text
            with open(temp_filename, "rb") as audio_file:
                transcript = self.voice_client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )
            
            transcribed_text = transcript.text
            print(f"Transcribed: {transcribed_text}")
            return transcribed_text
        
        finally:
            # Clean up temporary file
            if os.path.exists(temp_filename):
                os.remove(temp_filename)
    
    def text_to_speech(self, text: str) -> None:
        """
        Convert text to speech using OpenAI's text-to-speech API and play it.
        
        Args:
            text (str): Text to convert to speech
        """
        response = self.voice_client.audio.speech.create(
            model="tts-1",
            voice=self.voice_id,
            input=text,
            response_format="mp3"  # Explicitly request mp3 format
        )
        
        # Get the audio data as bytes
        audio_data = response.content
        
        # Use temporary file to save audio then play it
        import tempfile
        import os
        import platform
        import subprocess
        
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_file:
            temp_filename = temp_file.name
            temp_file.write(audio_data)
        
        try:
            # Play using system commands
            system = platform.system()
            
            if system == "Darwin":  # macOS
                subprocess.call(["afplay", temp_filename])
            elif system == "Linux":
                subprocess.call(["mpg123", temp_filename])
            elif system == "Windows":
                os.startfile(temp_filename)
            else:
                print("Unsupported platform for audio playback")
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_filename):
                os.remove(temp_filename)
    
    async def voice_run(self) -> str:
        """
        Run the agent in voice mode: speech-to-text, process with the agent, and text-to-speech.
        
        Returns:
            str: The agent's response text
        """
        # Get user input via speech
        user_input = self.speech_to_text()
        
        # Process with the agent
        response = await self.run(user_input)
        
        # Convert response to speech
        self.text_to_speech(response)
        
        return response
    
    async def voice_conversation(self, turns: int = 3) -> None:
        """
        Conduct a voice conversation with the agent for a specified number of turns.
        
        Args:
            turns (int): Number of conversation turns
        """
        for _ in range(turns):
            await self.voice_run()
            
        print("Voice conversation completed.")


if __name__ == "__main__":
    # Example usage
    agent = VoiceAgent(
        name="Voice Assistant",
        instructions="You are a helpful voice assistant. Keep your responses concise and conversational.",
        model="gpt-4.1-nano",
        voice_id="alloy"  # Options: alloy, echo, fable, onyx, nova, shimmer
    )
    
    asyncio.run(agent.voice_conversation(turns=3)) 