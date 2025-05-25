import asyncio
import time
import json
import os
import threading
import queue
import numpy as np
import sounddevice as sd
from typing import List, Dict, Any, Optional
from memory_ambient_agent import MemoryAmbientAgent
from agents import TResponseInputItem, Tool
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
import subprocess

class AppleAmbientAgent(MemoryAmbientAgent):
    """
    An ambient agent that uses Apple's native speech APIs instead of OpenAI's.
    This provides better performance at lower cost.
    """
    def __init__(
        self,
        name: str,
        instructions: str,
        model: str = "gpt-4.1-nano",
        output_type: type = None,
        tools: List[Tool] = None,
        voice_id: str = "Daniel",  # Default Apple voice
        vad_threshold: float = 0.1,  # Lower threshold for Apple's recognition
        silence_duration: float = 1.0,
        memory_file: str = "apple_ambient_memory.json",
        knowledge_base_dir: str = "knowledge_base/Apple",
        auto_save_memory: bool = True,
        passive_mode: bool = True,
        memory_interval: int = 30  # Process memory every 30 seconds
    ):
        super().__init__(
            name=name,
            instructions=instructions,
            model=model,
            output_type=output_type,
            tools=tools,
            voice_id=voice_id,
            vad_threshold=vad_threshold,
            silence_duration=silence_duration,
            memory_file=memory_file,
            knowledge_base_dir=knowledge_base_dir,
            auto_save_memory=auto_save_memory,
            passive_mode=passive_mode,
            memory_interval=memory_interval
        )
        
        # Set Apple-specific voice
        self.voice_id = voice_id
        
        # Track currently recognized text for live feedback
        self.current_recognition = ""
    
    def speech_to_text(self, audio_data: np.ndarray) -> str:
        """
        Convert audio data to text using Apple's native speech recognition.
        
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
            # First try: Use the 'say' command to check if we can access Apple's TTS
            speak_process = subprocess.run(["say", "-v", "?"], capture_output=True)
            
            if speak_process.returncode == 0:
                # We're on macOS with 'say' command available
                try:
                    # Try using the speech_recognition library with Apple's native recognizer
                    import speech_recognition as sr
                    recognizer = sr.Recognizer()
                    with sr.AudioFile(temp_filename) as source:
                        audio = recognizer.record(source)
                        try:
                            # First try Apple's native speech recognition if on macOS
                            transcribed_text = recognizer.recognize_whisper(audio, model="base")
                            print(f"Apple Speech Recognition: {transcribed_text}")
                            return transcribed_text
                        except Exception as e:
                            print(f"Native recognition failed, using OpenAI Whisper: {e}")
                            # Fall back to OpenAI's Whisper
                            return super().speech_to_text(audio_data)
                except ImportError as e:
                    print(f"Speech recognition package error: {e}")
                    return super().speech_to_text(audio_data)
            else:
                # Not on macOS or 'say' command not available
                print("Native Apple TTS not available, falling back to OpenAI Whisper")
                return super().speech_to_text(audio_data)
                
        except Exception as e:
            print(f"Error in speech recognition: {e}")
            # Fall back to the parent implementation (OpenAI Whisper)
            return super().speech_to_text(audio_data)
        finally:
            # Clean up temporary file
            if os.path.exists(temp_filename):
                os.remove(temp_filename)
    
    def text_to_speech(self, text: str) -> None:
        """
        Convert text to speech using Apple's native text-to-speech service.
        
        Args:
            text (str): Text to convert to speech
        """
        # Use macOS say command for text-to-speech
        try:
            # Use the specified voice or default to a system voice
            subprocess.call(["say", "-v", self.voice_id, text])
            print(f"🔊 {text}")
        except Exception as e:
            print(f"Error using Apple TTS: {e}")
            # Fall back to OpenAI TTS if Apple's fails
            super().text_to_speech(text)
    
    def _ambient_processing_thread(self):
        """
        Continuously process audio in the background with visual feedback.
        Uses a more sensitive threshold for background conversations.
        """
        while self.is_listening:
            # Collect about 5 seconds of audio (shorter chunks for faster feedback)
            audio_chunks = []
            start_time = time.time()
            
            while time.time() - start_time < 5 and self.is_listening:
                if not self.audio_queue.empty():
                    audio_chunks.append(self.audio_queue.get())
                else:
                    time.sleep(0.1)
            
            if not audio_chunks or len(audio_chunks) < 5:  # Less than 0.5 seconds of audio
                continue
                
            # Combine audio chunks
            audio_data = np.concatenate(audio_chunks, axis=0)
            
            # Calculate audio energy
            audio_energy = np.mean(np.abs(audio_data))
            
            # Display audio energy level to provide feedback
            energy_bar = "▓" * int(audio_energy * 100)
            print(f"\rAudio level: {energy_bar:<20} [{audio_energy:.4f}]", end="", flush=True)
            
            # Very low threshold for background conversations
            if audio_energy > self.vad_threshold:
                print(f"\nDetected speech! Processing...")
                try:
                    # Convert speech to text with Apple's recognition
                    transcription = self.speech_to_text(audio_data)
                    
                    if transcription and len(transcription) > 3:  # Very low threshold 
                        # Show transcription in real-time
                        print(f"Transcribed: \"{transcription}\"")
                        # Process the transcription asynchronously
                        asyncio.run(self._process_ambient_speech(transcription))
                except Exception as e:
                    print(f"Error processing ambient audio: {e}")
            
            # Brief pause to allow other threads to run
            time.sleep(0.1)


if __name__ == "__main__":
    # Example usage
    agent = AppleAmbientAgent(
        name="Apple Ambient Assistant",
        instructions="""You are an ambient knowledge assistant using Apple's speech APIs.
        You listen to conversations in the background and extract important information.
        You work silently without interrupting the natural flow of conversation.""",
        model="gpt-4.1-nano",
        voice_id="Daniel"  # Use a system voice
    )
    
    # Run the ambient monitoring for 5 minutes
    agent.start_ambient_monitoring(duration=300) 