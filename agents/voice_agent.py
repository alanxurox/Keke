import asyncio
from typing import List, Optional
from base_agent import BaseAgent
from agents import TResponseInputItem, Tool
from services import VoiceService, VoiceConfig


class VoiceAgent(BaseAgent):
    """
    A voice-enabled agent that extends BaseAgent with speech-to-text and text-to-speech capabilities.
    Uses the VoiceService for all audio processing functionality.
    """
    
    def __init__(
        self, 
        name: str, 
        instructions: str, 
        model: str = "gpt-4.1-nano", 
        output_type: type = None, 
        tools: List[Tool] = None,
        voice_config: VoiceConfig = None
    ):
        super().__init__(
            name=name,
            instructions=instructions,
            model=model,
            output_type=output_type,
            tools=tools or []
        )
        
        # Initialize voice service
        self.voice_service = VoiceService(voice_config)
        
        # Voice interaction state
        self.is_voice_mode = False
    
    def speech_to_text(self) -> str:
        """
        Record and transcribe speech using the voice service.
        
        Returns:
            str: Transcribed text
        """
        return self.voice_service.speech_to_text()
    
    def text_to_speech(self, text: str) -> None:
        """
        Convert text to speech using the voice service.
        
        Args:
            text: Text to convert to speech
        """
        self.voice_service.text_to_speech(text)
    
    async def voice_run(self, user_input: str = None) -> str:
        """
        Run the agent in voice mode: speech-to-text, process with the agent, and text-to-speech.
        
        Args:
            user_input: Optional text input. If None, will record from microphone.
        
        Returns:
            str: The agent's response text
        """
        # Get user input via speech if not provided
        if user_input is None:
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
            turns: Number of conversation turns
        """
        print(f"Starting voice conversation for {turns} turns...")
        
        for turn in range(1, turns + 1):
            print(f"\n--- Turn {turn}/{turns} ---")
            try:
                await self.voice_run()
            except KeyboardInterrupt:
                print("\nVoice conversation interrupted by user.")
                break
            except Exception as e:
                print(f"Error in voice conversation: {e}")
                break
        
        print("Voice conversation completed.")
    
    def start_continuous_voice_mode(self, wake_word: str = None):
        """
        Start continuous voice mode where the agent listens and responds.
        
        Args:
            wake_word: Optional wake word to activate the agent
        """
        if self.is_voice_mode:
            print("Voice mode already active")
            return
        
        self.is_voice_mode = True
        
        def on_speech_detected(transcription: str):
            """Callback for when speech is detected"""
            if wake_word:
                if not self.voice_service.detect_wake_word(transcription, wake_word):
                    return
                
                # Remove wake word from transcription
                clean_transcription = transcription.lower().replace(wake_word.lower(), "").strip()
                if not clean_transcription:
                    self.text_to_speech("How can I help you?")
                    return
                transcription = clean_transcription
            
            try:
                # Process the transcription
                response = asyncio.run(self.run(transcription))
                self.text_to_speech(response)
            except Exception as e:
                print(f"Error processing speech: {e}")
                self.text_to_speech("Sorry, I encountered an error processing your request.")
        
        # Start continuous listening
        print(f"Starting continuous voice mode{' with wake word: ' + wake_word if wake_word else ''}")
        print("Listening... Press Ctrl+C to stop.")
        
        try:
            self.voice_service.start_continuous_listening(on_speech_detected)
            
            # Keep the main thread alive
            while self.is_voice_mode:
                asyncio.run(asyncio.sleep(0.1))
                
        except KeyboardInterrupt:
            print("\nStopping voice mode...")
        finally:
            self.stop_continuous_voice_mode()
    
    def stop_continuous_voice_mode(self):
        """Stop continuous voice mode"""
        if not self.is_voice_mode:
            return
        
        self.is_voice_mode = False
        self.voice_service.stop_continuous_listening()
        print("Voice mode stopped.")
    
    def get_voice_activity_level(self) -> float:
        """
        Get current voice activity level from the voice service.
        
        Returns:
            float: Voice activity level (0.0 to 1.0)
        """
        # This would need audio data from the voice service
        # For now, return 0.0 as placeholder
        return 0.0 