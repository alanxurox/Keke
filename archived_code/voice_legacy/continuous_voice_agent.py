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
from utils.transcript_manager import TranscriptManager
from services.chat_service import MessageRecord, ChatService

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
        voice_id: str = "alloy",
        wake_word: str = "hey keke",
        vad_threshold: float = 0.2,
        silence_duration: float = 1.5,
        chat_service: ChatService = None,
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

        # Manage transcripts (closed captions)
        self.transcript_manager = TranscriptManager()
        self.chat_service = chat_service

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
        
        transcribed_text = "" # Initialize transcribed_text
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
            return self.wake_word in transcribed_text, transcribed_text # Return both boolean and the text
            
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
        capture_started = False
        min_capture_samples = int(0.5 * 24000)  # Capture at least 0.5s of speech
        print("Speak now...")

        while True:
            # Pull data from the queue if available
            if not self.audio_queue.empty():
                audio_chunk = self.audio_queue.get()
                speech_buffer.append(audio_chunk)
                capture_started = True

                # Voice activity detection – energy-based
                audio_energy = np.mean(np.abs(audio_chunk))

                if audio_energy < self.vad_threshold:
                    # Potential silence
                    if silence_start is None:
                        silence_start = time.time()
                    elif time.time() - silence_start > self.silence_duration and len(speech_buffer) * len(audio_chunk) > min_capture_samples:
                        # Enough silence after some speech
                        break
                else:
                    silence_start = None  # Reset if speech continues

            else:
                # No data available – small sleep to avoid busy loop
                time.sleep(0.01)

            # Failsafe: stop after 15 seconds to avoid infinite loop
            if capture_started and len(speech_buffer) * 0.02 > 15:  # assuming 20 ms chunks
                break

        # Combine captured chunks into single array
        if speech_buffer:
            return np.concatenate(speech_buffer, axis=0)
        # Return empty array if nothing captured
        return np.empty((0, 1), dtype=np.float32)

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
                # Run afplay in a non-blocking way
                subprocess.Popen(["afplay", temp_filename])
            elif system == "Linux":
                subprocess.Popen(["mpg123", temp_filename])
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
            accumulated_audio_for_command = [] # Buffer for storing audio chunks after wake word
            is_command_mode = False # Flag to indicate if we are capturing a command after wake word

            while time.time() < end_time:
                # Collect a short audio segment (e.g., 1-2 seconds)
                current_segment_buffer = []
                segment_duration = 0
                # Attempt to get ~1.5 seconds of audio for transcription
                # Max 75 chunks of ~20ms each (sounddevice buffer size might vary)
                max_chunks_for_segment = 75 

                while segment_duration < self.silence_duration and len(current_segment_buffer) < max_chunks_for_segment:
                    if not self.audio_queue.empty():
                        audio_chunk = self.audio_queue.get()
                        current_segment_buffer.append(audio_chunk)
                        # Crude estimation of duration, assumes fixed chunk size from callback
                        # A more precise way would be to count frames / sample rate
                        segment_duration += len(audio_chunk) / 24000.0 
                    else:
                        # If not in command mode, and queue is empty, sleep briefly to yield
                        if not is_command_mode:
                            await asyncio.sleep(0.05) # Yield control if queue is empty
                        else: # if in command mode, process faster
                            await asyncio.sleep(0.01)
                    # If we are accumulating a command, we might want to break sooner or later based on VAD
                    # For now, let's assume command mode also fills the segment or VAD in _collect_speech handles it
                    if not current_segment_buffer and not self.audio_queue.empty():
                        # If buffer is empty but queue has data, try to get it next iteration
                        continue
                    if not current_segment_buffer and self.audio_queue.empty() and not is_command_mode:
                        # If queue and buffer are empty, and not capturing command, just wait for more audio
                        await asyncio.sleep(0.1)
                        break # break inner loop to re-evaluate outer time loop
                
                if not current_segment_buffer:
                    if not self.is_listening: break # Stop if listening has been externally stopped
                    continue # No audio collected, loop again
                    
                segment_audio = np.concatenate(current_segment_buffer, axis=0)

                if not is_command_mode:
                    # Transcribe segment to check for wake word
                    wake_word_detected, transcribed_segment_text = self._detect_wake_word(segment_audio)
                    
                    if wake_word_detected:
                        print(f"Wake word detected! Full text: '{transcribed_segment_text}'")
                        play_beep()  # Audio feedback
                        is_command_mode = True
                        # Extract text after wake word, if any, as start of command
                        command_start_text = transcribed_segment_text.lower().split(self.wake_word, 1)[-1].strip()
                        current_command_audio = [segment_audio] # Start with the segment that contained the wake word
                        current_command_text = [command_start_text] if command_start_text else []

                        if command_start_text:
                            print(f"Command started with: '{command_start_text}'")
                        
                        # Now, continue collecting speech for the rest of the command using VAD logic
                        # similar to _collect_speech but adapted for live appending.
                        silence_start_for_command = None
                        min_capture_samples_for_command = int(0.5 * 24000) # 0.5s of speech

                        # Max command duration to prevent infinite loop, e.g., 10 seconds after wake word
                        command_collection_end_time = time.time() + 10 

                        print("Listening for full command...")
                        while time.time() < command_collection_end_time:
                            if not self.audio_queue.empty():
                                audio_chunk = self.audio_queue.get()
                                current_command_audio.append(audio_chunk)
                                
                                # VAD for command completion
                                audio_energy = np.mean(np.abs(audio_chunk))
                                if audio_energy < self.vad_threshold:
                                    if silence_start_for_command is None:
                                        silence_start_for_command = time.time()
                                    elif time.time() - silence_start_for_command > self.silence_duration:
                                        print("Command ended due to silence.")
                                        break # End of command detected
                                else:
                                    silence_start_for_command = None # Reset silence timer
                            else:
                                # If queue is empty, but we haven't hit silence duration, wait a bit
                                if silence_start_for_command and (time.time() - silence_start_for_command < self.silence_duration):
                                    await asyncio.sleep(0.05)
                                    continue
                                elif not silence_start_for_command: # Still expecting speech
                                    await asyncio.sleep(0.05)
                                    continue
                                else: # Silence duration might be met with an empty queue
                                    print("Command potentially ended with empty queue post-silence start.")
                                    break
                        
                        speech_data = np.concatenate(current_command_audio, axis=0)
                        
                        if len(speech_data) > 0:
                            # Transcribe the fully collected command audio
                            # This transcription now includes the initial segment plus subsequently collected audio.
                            full_command_text = self.speech_to_text(speech_data)
                            
                            if full_command_text:
                                print(f"[SELF] {full_command_text}")
                                self.transcript_manager.add(full_command_text, speaker="self")
                                if self.chat_service:
                                    msg = MessageRecord(
                                        sender=self.name,
                                        message=full_command_text,
                                        receivers=["system"],
                                    )
                                    self.chat_service.send_to_chat(msg)
                                response = await self.run(full_command_text)
                                self.text_to_speech(response)
                        is_command_mode = False # Reset for next wake word cycle
                        # Queue has been consumed for the command; next loop will get fresh audio.
                else:
                    # This else block (is_command_mode == True) might not be strictly necessary
                    # if _collect_speech handles all command audio collection. Retained for clarity.
                    # This path should ideally not be hit if is_command_mode is reset correctly.
                    print("Warning: Unexpected state is_command_mode=True here.")
                    is_command_mode = False # Ensure reset

                # Ambient processing of the transcribed segment if not a command start
                if not is_command_mode and transcribed_segment_text and not self.wake_word in transcribed_segment_text.lower():
                    # Check if the segment has meaningful ambient speech
                    # This check is basic; more sophisticated VAD or speech detection might be needed
                    if len(transcribed_segment_text.strip()) > 5: # Arbitrary length for "meaningful"
                        await self._process_ambient_speech(transcribed_segment_text) # Process non-command speech
                
                # Clear the queue after processing OR if it was a command that finished
                # This needs careful handling to not discard audio for the next loop
                # If not in command mode, the audio in current_segment_buffer has been processed.
                # If in command mode, _collect_speech would have consumed its needed audio.
                # It's safer to let the queue be consumed naturally at the start of the loop.
                # Removing explicit full queue clear here.
                # while not self.audio_queue.empty():
                #     self.audio_queue.get()
                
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
        if self.is_listening:
            print("Already listening. Stop current mode before starting ambient listening.")
            return

        self.is_listening = True
        # Reset audio queue for a fresh start in ambient mode
        self.audio_queue = queue.Queue()
        
        # Start the listening thread
        self.listen_thread = threading.Thread(target=self._listen_thread_func, daemon=True)
        self.listen_thread.start()
        
        # Start the ambient processing thread
        self.ambient_thread = threading.Thread(target=self._ambient_processing_thread_entry, daemon=True)
        self.ambient_thread.start()
        print("Ambient listening started.")

    def _listen_thread_func(self):
        """Dedicated thread function to capture audio and put it into the queue."""
        try:
            # Use a local stream instance for this thread
            stream = sd.InputStream(
                samplerate=24000,
                channels=1,
                dtype=np.float32,
                callback=self._audio_callback # This callback adds to self.audio_queue
            )
            stream.start()
            print("[Listen Thread] Started audio stream.")
            while self.is_listening: # Loop as long as agent is in a listening state
                time.sleep(0.1) # Keep thread alive, audio is captured by callback
            stream.stop()
            stream.close()
            print("[Listen Thread] Stopped audio stream.")
        except Exception as e:
            print(f"[Listen Thread] Error: {e}")
    
    def _ambient_processing_thread_entry(self):
        """Entry point for the ambient processing thread to set up an asyncio loop."""
        asyncio.run(self._ambient_processing_loop())

    async def _ambient_processing_loop(self):
        """
        Continuously process audio in the background to detect conversations
        and extract important information without requiring a wake word.
        Runs in its own asyncio loop if started via _ambient_processing_thread_entry.
        """
        while self.is_listening:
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
                        await self._process_ambient_speech(transcription)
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
        # Save ambient speech as coming from a guest
        print(f"[GUEST] {transcription}")
        self.transcript_manager.add(transcription, speaker="guest")
        # Send to group chat if available
        if self.chat_service:
            msg = MessageRecord(
                sender="guest",
                message=transcription,
                receivers=["system"],
            )
            self.chat_service.send_to_chat(msg)

    def on_chat_message(self, message_record: MessageRecord):
        """Receive a message from the group chat addressed to this agent and speak it."""
        print(f"[CHAT TO {self.name}] {message_record.message}")
        self.text_to_speech(message_record.message)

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