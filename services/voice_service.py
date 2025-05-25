import asyncio
import numpy as np
import sounddevice as sd
import speech_recognition as sr
import threading
import time
import queue
import tempfile
import wave
import os
import platform
import subprocess
from typing import Optional, Callable, Any
from openai import OpenAI
from utils.audio_utils import record_audio, play_beep
from pydantic import BaseModel, Field


class VoiceConfig(BaseModel):
    """Configuration for voice service"""
    voice_id: str = "alloy"
    vad_threshold: float = 0.2
    silence_duration: float = 1.5
    sample_rate: int = 24000
    chunk_size: int = 1024
    audio_format: str = "mp3"


class VoiceService:
    """
    Service for handling voice-related functionality including speech-to-text,
    text-to-speech, and continuous audio monitoring.
    """
    
    def __init__(self, config: VoiceConfig = None):
        self.config = config or VoiceConfig()
        self.voice_client = OpenAI()
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()
        
        # Continuous listening state
        self.is_listening = False
        self.listen_thread = None
        self.audio_queue = queue.Queue()
        self.transcription_callback = None
        
        # Voice Activity Detection
        self.vad_threshold = self.config.vad_threshold
        self.silence_duration = self.config.silence_duration
        
        # Calibrate microphone for ambient noise
        self._calibrate_microphone()
    
    def _calibrate_microphone(self):
        """Calibrate microphone for ambient noise"""
        try:
            with self.microphone as source:
                print("Calibrating microphone for ambient noise...")
                self.recognizer.adjust_for_ambient_noise(source, duration=1)
                print("Microphone calibrated.")
        except Exception as e:
            print(f"Warning: Could not calibrate microphone: {e}")
    
    def speech_to_text(self, audio_data: np.ndarray = None) -> str:
        """
        Convert speech to text using OpenAI's Whisper model.
        
        Args:
            audio_data: Optional audio data array. If None, records from microphone.
            
        Returns:
            str: Transcribed text
        """
        if audio_data is None:
            print("Recording audio... Press Enter to stop.")
            audio_data = record_audio()
        
        # Save audio to temporary file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
            temp_filename = temp_file.name
            
        try:
            with wave.open(temp_filename, 'wb') as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)  # 16-bit audio
                wf.setframerate(self.config.sample_rate)
                wf.writeframes((audio_data * 32767).astype(np.int16).tobytes())
            
            # Use OpenAI's Whisper model
            with open(temp_filename, "rb") as audio_file:
                transcript = self.voice_client.audio.transcriptions.create(
                    model="whisper-1",
                    file=audio_file
                )
            
            return transcript.text
            
        finally:
            if os.path.exists(temp_filename):
                os.remove(temp_filename)
    
    def text_to_speech(self, text: str) -> None:
        """
        Convert text to speech using OpenAI's TTS API.
        
        Args:
            text: Text to convert to speech
        """
        response = self.voice_client.audio.speech.create(
            model="tts-1",
            voice=self.config.voice_id,
            input=text,
            response_format=self.config.audio_format
        )
        
        # Save and play audio
        with tempfile.NamedTemporaryFile(suffix=f".{self.config.audio_format}", delete=False) as temp_file:
            temp_filename = temp_file.name
            temp_file.write(response.content)
        
        try:
            self._play_audio_file(temp_filename)
        finally:
            if os.path.exists(temp_filename):
                os.remove(temp_filename)
    
    def _play_audio_file(self, filename: str):
        """Play audio file using system commands"""
        system = platform.system()
        
        try:
            if system == "Darwin":  # macOS
                subprocess.call(["afplay", filename])
            elif system == "Linux":
                subprocess.call(["mpg123", filename])
            elif system == "Windows":
                os.startfile(filename)
            else:
                print("Unsupported platform for audio playback")
        except Exception as e:
            print(f"Error playing audio: {e}")
    
    def start_continuous_listening(self, callback: Callable[[str], None]):
        """
        Start continuous listening for speech with automatic transcription.
        
        Args:
            callback: Function to call with transcribed text
        """
        if self.is_listening:
            print("Already listening")
            return
        
        self.transcription_callback = callback
        self.is_listening = True
        
        # Start listening thread
        self.listen_thread = threading.Thread(target=self._continuous_listen_thread)
        self.listen_thread.daemon = True
        self.listen_thread.start()
        
        print("Started continuous listening...")
    
    def stop_continuous_listening(self):
        """Stop continuous listening"""
        self.is_listening = False
        if self.listen_thread:
            self.listen_thread.join(timeout=2)
        print("Stopped continuous listening.")
    
    def _continuous_listen_thread(self):
        """Background thread for continuous listening"""
        while self.is_listening:
            try:
                with self.microphone as source:
                    # Listen for audio with timeout
                    audio = self.recognizer.listen(
                        source, 
                        timeout=1, 
                        phrase_time_limit=5
                    )
                
                # Convert to numpy array and transcribe
                audio_data = np.frombuffer(audio.get_wav_data(), dtype=np.int16)
                audio_data = audio_data.astype(np.float32) / 32768.0
                
                # Check if audio has sufficient volume
                if np.max(np.abs(audio_data)) > self.vad_threshold:
                    try:
                        # Transcribe using OpenAI Whisper
                        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
                            temp_filename = temp_file.name
                        
                        # Save audio data
                        with wave.open(temp_filename, 'wb') as wf:
                            wf.setnchannels(1)
                            wf.setsampwidth(2)
                            wf.setframerate(audio.sample_rate)
                            wf.writeframes(audio.get_wav_data())
                        
                        # Transcribe
                        with open(temp_filename, "rb") as audio_file:
                            transcript = self.voice_client.audio.transcriptions.create(
                                model="whisper-1",
                                file=audio_file
                            )
                        
                        # Clean up
                        if os.path.exists(temp_filename):
                            os.remove(temp_filename)
                        
                        # Call callback with transcription
                        if transcript.text.strip() and self.transcription_callback:
                            self.transcription_callback(transcript.text.strip())
                            
                    except Exception as e:
                        print(f"Transcription error: {e}")
                        
            except sr.WaitTimeoutError:
                # Timeout is expected, continue listening
                continue
            except Exception as e:
                print(f"Listening error: {e}")
                time.sleep(0.1)
    
    def detect_wake_word(self, text: str, wake_word: str) -> bool:
        """
        Detect if wake word is present in text.
        
        Args:
            text: Text to search
            wake_word: Wake word to detect
            
        Returns:
            bool: True if wake word detected
        """
        if not wake_word:
            return True  # No wake word means always active
        
        return wake_word.lower() in text.lower()
    
    def get_voice_activity_level(self, audio_data: np.ndarray) -> float:
        """
        Get voice activity level from audio data.
        
        Args:
            audio_data: Audio data array
            
        Returns:
            float: Voice activity level (0.0 to 1.0)
        """
        return float(np.max(np.abs(audio_data))) 