import asyncio
import time
import threading
import queue
import numpy as np
import sounddevice as sd
from typing import List, Optional, Dict, Any
from base_agent import BaseAgent
from agents import TResponseInputItem, Tool
from utils.audio_utils import record_audio, play_beep, AudioPlayer

class ContinuousVoiceAgent(BaseAgent):
    """
    A voice-enabled agent with continuous listening capability.
    It can detect voice activity, process speech, and respond with voice.
    """
    def __init__(
        self, 
        name: str, 
        instructions: str, 
        model: str = "gpt-4.1-nano-mini", 
        output_type: type = None, 
        tools: List[Tool] = None,
        voice_id: str = "alloy",  # Default OpenAI voice
        wake_word: str = "hey keke",
        vad_threshold: float = 0.2,
        silence_duration: float = 1.5
    ):
        super().__init__(
            name=name,
            instructions=instructions,
            model=model,
            output_type=output_type,
            tools=tools or []
        )
        self.voice_id = voice_id
        self.wake_word = wake_word.lower()
        self.vad_threshold = vad_threshold
        self.silence_duration = silence_duration
        self.is_listening = False
        self.audio_queue = queue.Queue()
        self._setup_voice_client()

    def _setup_voice_client(self):
        """Initialize OpenAI client for voice capabilities"""
        from openai import OpenAI
        self.voice_client = OpenAI()

    def _audio_callback(self, indata, frames, time_info, status):
        """Callback for audio stream to process incoming audio data"""
        if status:
            print(f"Audio callback status: {status}")
        
        # Add the audio data to the queue
        if self.is_listening:
            self.audio_queue.put(indata.copy())

    def start_listening(self):
        """Start the continuous listening process"""
        self.is_listening = True
        self.stream = sd.InputStream(
            samplerate=24000,
            channels=1, 
            dtype=np.float32,
            callback=self._audio_callback
        )
        self.stream.start()
        print(f"Listening for wake word: '{self.wake_word}'...")

    def stop_listening(self):
        """Stop the continuous listening process"""
        if hasattr(self, 'stream'):
            self.stream.stop()
            self.stream.close()
        self.is_listening = False
        # Clear the audio queue
        while not self.audio_queue.empty():
            self.audio_queue.get()
        print("Stopped listening.")

    def _detect_wake_word(self, audio_data: np.ndarray) -> bool:
        """
        Detect if the wake word is in the audio data.
        
        Args:
            audio_data: Numpy array of audio data
            
        Returns:
            bool: True if wake word detected, False otherwise
        """
        # Save audio to a temporary file
        import tempfile
        import wave
        import os
        
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_filename = temp_file.name
            
        with wave.open(temp_filename, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit audio
            wf.setframerate(24000)
            wf.writeframes((audio_data * 32767).astype(np.int16).tobytes())
        
        try:
            # Use OpenAI's Whisper model for wake word detection
            with open(temp_filename, "rb") as audio_file:
                transcript = self.voice_client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )
            
            transcribed_text = transcript.text.lower()
            print(f"Wake word check: {transcribed_text}")
            
            # Check if wake word is in the transcribed text
            return self.wake_word in transcribed_text
            
        finally:
            # Clean up temporary file
            if os.path.exists(temp_filename):
                os.remove(temp_filename)

    def _collect_speech(self) -> np.ndarray:
        """
        Collect speech until a silence is detected.
        
        Returns:
            np.ndarray: Audio data containing the speech
        """
        speech_buffer = []
        silence_start = None
        print("Speak now...")
        
        while True:
            # Check if there's data in the queue
            if not self.audio_queue.empty():
                audio_chunk = self.audio_queue.get()
                speech_buffer.append(audio_chunk)
                
                # Check for silence (low audio energy)
                audio_energy = np.mean(np.abs(audio_chunk))
                
                if audio_energy < self.vad_threshold:
                    if silence_start is None:
                        silence_start = time.time()
                    elif time.time() - silence_start > self.silence_duration:
                        # Silence detected for long enough
                        break
                else:
                    silence_start = None
            
            time.sleep(0.01)
        
        # Combine all audio chunks
        if speech_buffer:
            speech_data = np.concatenate(speech_buffer, axis=0)
        else:
            speech_data = np.empty((0, 1), dtype=np.float32)
            
        return speech_data

    def speech_to_text(self, audio_data: np.ndarray) -> str:
        """
        Convert audio data to text using OpenAI's Whisper model.
        
        Args:
            audio_data: Numpy array of audio data
            
        Returns:
            str: Transcribed text
        """
        # Save audio to a temporary file
        import tempfile
        import wave
        import os
        
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_filename = temp_file.name
            
        with wave.open(temp_filename, 'wb') as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)  # 16-bit audio
            wf.setframerate(24000)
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

    async def continuous_listen(self, duration: int = 60):
        """
        Continuously listen for the wake word and process commands.
        
        Args:
            duration (int): Duration to listen in seconds, default is 60
        """
        self.start_listening()
        
        try:
            end_time = time.time() + duration
            
            while time.time() < end_time:
                # Collect 3 seconds of audio to check for wake word
                wake_buffer = []
                for _ in range(3 * 10):  # ~3 seconds of audio at 10 chunks per second
                    if not self.audio_queue.empty():
                        wake_buffer.append(self.audio_queue.get())
                    time.sleep(0.1)
                
                if not wake_buffer:
                    continue
                    
                wake_audio = np.concatenate(wake_buffer, axis=0)
                
                # Check for wake word
                if self._detect_wake_word(wake_audio):
                    # Wake word detected, collect speech
                    play_beep()  # Audio feedback that wake word was detected
                    speech_data = self._collect_speech()
                    
                    if len(speech_data) > 0:
                        # Convert speech to text
                        user_input = self.speech_to_text(speech_data)
                        
                        if user_input:
                            # Process with the agent
                            response = await self.run(user_input)
                            
                            # Convert response to speech
                            self.text_to_speech(response)
                
                # Clear the queue after processing
                while not self.audio_queue.empty():
                    self.audio_queue.get()
                
        finally:
            self.stop_listening()

    async def voice_interaction(self, duration: int = 60):
        """
        Start a voice interaction session for a specified duration.
        
        Args:
            duration (int): Duration of the session in seconds
        """
        print(f"Starting voice interaction for {duration} seconds.")
        print(f"Say '{self.wake_word}' to activate the assistant.")
        
        await self.continuous_listen(duration)
        
        print("Voice interaction session ended.")

    def start_ambient_listening(self):
        """
        Start listening in ambient mode (passive background listening).
        This method doesn't require a wake word and continuously processes audio.
        """
        self.is_listening = True
        self.audio_queue = queue.Queue()
        
        # Start the listening thread
        self.listen_thread = threading.Thread(target=self._listen_thread_func)
        self.listen_thread.daemon = True
        self.listen_thread.start()
        
        # Start the ambient processing thread
        self.ambient_thread = threading.Thread(target=self._ambient_processing_thread)
        self.ambient_thread.daemon = True
        self.ambient_thread.start()
    
    def _ambient_processing_thread(self):
        """
        Continuously process audio in the background to detect conversations
        and extract important information without requiring a wake word.
        """
        while self.is_listening:
            # Collect about 10 seconds of audio
            audio_chunks = []
            start_time = time.time()
            
            while time.time() - start_time < 10 and self.is_listening:
                if not self.audio_queue.empty():
                    audio_chunks.append(self.audio_queue.get())
                else:
                    time.sleep(0.1)
            
            if not audio_chunks or len(audio_chunks) < 10:  # Less than 1 second of audio
                continue
                
            # Combine audio chunks
            audio_data = np.concatenate(audio_chunks, axis=0)
            
            # Process if energy is above background threshold (someone is speaking)
            if np.mean(np.abs(audio_data)) > self.vad_threshold * 0.8:
                try:
                    # Convert speech to text without requiring wake word
                    transcription = self.speech_to_text(audio_data)
                    
                    if transcription and len(transcription) > 10:  # Meaningful speech detected
                        # Process the transcription asynchronously
                        asyncio.run(self._process_ambient_speech(transcription))
                except Exception as e:
                    print(f"Error processing ambient audio: {e}")
            
            # Brief pause to allow other threads to run
            time.sleep(0.1)
    
    async def _process_ambient_speech(self, transcription):
        """
        Process transcribed speech from ambient listening mode.
        
        Args:
            transcription: Transcribed text from ambient audio
        """
        # Analysis should happen here, but implementation depends on the 
        # memory_voice_agent.py file which handles knowledge extraction
        pass

if __name__ == "__main__":
    # Example usage
    agent = ContinuousVoiceAgent(
        name="Voice Assistant",
        instructions="You are a helpful voice assistant. Keep your responses concise and conversational.",
        model="gpt-4.1-nano",
        voice_id="alloy",  # Options: alloy, echo, fable, onyx, nova, shimmer
        wake_word="hey keke"
    )
    
    asyncio.run(agent.voice_interaction(duration=120))  # Run for 2 minutes 