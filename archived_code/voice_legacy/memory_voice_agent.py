import asyncio
import time
import json
import os
import numpy as np
import sounddevice as sd
from typing import List, Dict, Any, Optional, Set
from continuous_voice_agent import ContinuousVoiceAgent
from agents import TResponseInputItem, Tool
from utils.audio_utils import play_beep

class MemoryVoiceAgent(ContinuousVoiceAgent):
    """
    A voice-enabled agent with continuous listening capability and memory.
    It can detect voice activity, automatically process speech, respond with voice,
    and remember important information across conversations.
    """
    def __init__(
        self, 
        name: str, 
        instructions: str, 
        model: str = "gpt-4.1-nano", 
        output_type: type = None, 
        tools: List[Tool] = None,
        voice_id: str = "alloy",
        wake_word: str = "hey keke",
        vad_threshold: float = 0.2,
        silence_duration: float = 1.5,
        memory_file: str = "agent_memory.json",
        auto_save_memory: bool = True
    ):
        super().__init__(
            name=name,
            instructions=instructions,
            model=model,
            output_type=output_type,
            tools=tools or [],
            voice_id=voice_id,
            wake_word=wake_word,
            vad_threshold=vad_threshold,
            silence_duration=silence_duration
        )
        
        # Memory system
        self.memory_file = memory_file
        self.auto_save_memory = auto_save_memory
        self.memory = {
            "user_preferences": {},
            "important_topics": {},
            "conversation_history": [],
            "reminders": []
        }
        
        # Load existing memory if it exists
        self._load_memory()
        
        # Enhance instructions with memory context
        self._enhance_instructions()
        
    def _load_memory(self):
        """Load agent memory from file if it exists"""
        if os.path.exists(self.memory_file):
            try:
                with open(self.memory_file, 'r') as f:
                    self.memory = json.load(f)
                print(f"Loaded memory from {self.memory_file}")
            except Exception as e:
                print(f"Error loading memory: {e}")
    
    def _save_memory(self):
        """Save agent memory to file"""
        try:
            with open(self.memory_file, 'w') as f:
                json.dump(self.memory, f, indent=2)
            print(f"Saved memory to {self.memory_file}")
        except Exception as e:
            print(f"Error saving memory: {e}")
    
    def _enhance_instructions(self):
        """Enhance agent instructions with memory context"""
        memory_context = "\n\n# Memory Context\n"
        
        # Add user preferences
        if self.memory["user_preferences"]:
            memory_context += "## User Preferences\n"
            for key, value in self.memory["user_preferences"].items():
                memory_context += f"- {key}: {value}\n"
        
        # Add important topics
        if self.memory["important_topics"]:
            memory_context += "\n## Important Topics\n"
            for topic, details in self.memory["important_topics"].items():
                memory_context += f"- {topic}: {details['description']}\n"
        
        # Add reminders
        if self.memory["reminders"]:
            memory_context += "\n## Reminders\n"
            for reminder in self.memory["reminders"]:
                memory_context += f"- {reminder['text']}\n"
        
        # Add recent conversation summary (last 3 entries)
        if self.memory["conversation_history"]:
            memory_context += "\n## Recent Conversations\n"
            recent = self.memory["conversation_history"][-3:]
            for entry in recent:
                memory_context += f"- User mentioned: {entry['summary']}\n"
        
        # Append memory context to instructions
        self.instructions += memory_context
    
    async def _detect_topics(self, user_input: str, response: str) -> Dict[str, Any]:
        """
        Detect important topics in the conversation that should be remembered.
        
        Args:
            user_input: The user's input text
            response: The agent's response text
            
        Returns:
            Dict with detected topics and memory updates
        """
        # Create a prompt to analyze the conversation for important topics
        analysis_prompt = f"""
        Analyze this conversation snippet and identify any important information that should be remembered:
        
        User: {user_input}
        Assistant: {response}
        
        Extract ONLY the following (in JSON format):
        1. User preferences (if any)
        2. Important topics to remember (if any)
        3. Reminders to create (if any)
        4. A brief 1-sentence summary of what this conversation was about
        
        Format your response as valid JSON with these keys: "preferences", "topics", "reminders", "summary"
        If nothing relevant is found for a category, use an empty object or array.
        
        Your entire response must be valid JSON and nothing else.
        """
        
        # Use the agent's model to analyze the conversation
        self.chat_history.append({"role": "user", "content": analysis_prompt})
        result = await self.run(analysis_prompt)
        
        # Try to parse the result as JSON
        try:
            # Try to find JSON in the response
            json_start = result.find('{')
            json_end = result.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = result[json_start:json_end]
                try:
                    memory_updates = json.loads(json_str)
                    return memory_updates
                except json.JSONDecodeError:
                    # Try to clean the JSON string
                    import re
                    # Remove any non-JSON content
                    cleaned_json = re.sub(r'```json|```', '', json_str).strip()
                    memory_updates = json.loads(cleaned_json)
                    return memory_updates
            
            # Fallback to a default structure
            return {
                "preferences": {},
                "topics": {},
                "reminders": [],
                "summary": "General conversation"
            }
        except Exception as e:
            print(f"Error parsing topic detection result: {e}")
            print(f"Raw result: {result}")
            # Return a default structure
            return {
                "preferences": {},
                "topics": {},
                "reminders": [],
                "summary": "General conversation"
            }
    
    async def _update_memory(self, user_input: str, response: str):
        """
        Update the agent's memory based on the conversation.
        
        Args:
            user_input: The user's input text
            response: The agent's response text
        """
        # Detect topics and information to remember
        memory_updates = await self._detect_topics(user_input, response)
        
        # Update user preferences
        preferences = memory_updates.get("preferences", {})
        if isinstance(preferences, dict):
            for key, value in preferences.items():
                self.memory["user_preferences"][key] = value
        elif isinstance(preferences, list):
            for pref in preferences:
                if isinstance(pref, dict) and "key" in pref and "value" in pref:
                    self.memory["user_preferences"][pref["key"]] = pref["value"]
        
        # Update important topics
        topics = memory_updates.get("topics", {})
        if isinstance(topics, dict):
            for topic, description in topics.items():
                if isinstance(description, str):
                    self.memory["important_topics"][topic] = {
                        "description": description,
                        "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
                    }
                elif isinstance(description, dict) and "description" in description:
                    self.memory["important_topics"][topic] = {
                        "description": description["description"],
                        "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
                    }
        elif isinstance(topics, list):
            for topic in topics:
                if isinstance(topic, dict) and "topic" in topic and "description" in topic:
                    self.memory["important_topics"][topic["topic"]] = {
                        "description": topic["description"],
                        "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
                    }
                elif isinstance(topic, str):
                    self.memory["important_topics"][topic] = {
                        "description": topic,
                        "last_updated": time.strftime("%Y-%m-%d %H:%M:%S")
                    }
        
        # Add reminders
        reminders = memory_updates.get("reminders", [])
        if isinstance(reminders, list):
            for reminder in reminders:
                if isinstance(reminder, str):
                    self.memory["reminders"].append({
                        "text": reminder,
                        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "completed": False
                    })
                elif isinstance(reminder, dict) and "text" in reminder:
                    self.memory["reminders"].append({
                        "text": reminder["text"],
                        "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "completed": False
                    })
        
        # Add to conversation history
        self.memory["conversation_history"].append({
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "user_input": user_input,
            "response": response,
            "summary": memory_updates.get("summary", "General conversation")
        })
        
        # Limit history length to last 20 entries
        if len(self.memory["conversation_history"]) > 20:
            self.memory["conversation_history"] = self.memory["conversation_history"][-20:]
        
        # Auto-save memory if enabled
        if self.auto_save_memory:
            self._save_memory()
    
    async def process_speech(self, speech_data: np.ndarray) -> str:
        """
        Process speech data: convert to text, run through agent, and update memory.
        
        Args:
            speech_data: Audio data containing speech
            
        Returns:
            str: The agent's response text
        """
        # Convert speech to text
        user_input = self.speech_to_text(speech_data)
        
        if not user_input:
            return "I couldn't understand what you said. Could you please repeat?"
        
        # Process with the agent
        response = await self.run(user_input)
        
        # Update memory with the conversation
        await self._update_memory(user_input, response)
        
        return response
    
    async def continuous_listen_with_memory(self, duration: int = 60):
        """
        Continuously listen for the wake word and process commands with memory.
        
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
                
                # Check if audio is long enough (avoid "audio too short" error)
                if len(wake_audio) < 2400:  # 0.1 seconds at 24000 Hz
                    continue
                
                # Check for wake word
                try:
                    if self._detect_wake_word(wake_audio):
                        # Wake word detected, collect speech
                        play_beep()  # Audio feedback that wake word was detected
                        speech_data = self._collect_speech()
                        
                        # Check if speech data is long enough
                        if len(speech_data) > 2400:  # 0.1 seconds at 24000 Hz
                            # Process speech and update memory
                            response = await self.process_speech(speech_data)
                            
                            # Convert response to speech
                            self.text_to_speech(response)
                except Exception as e:
                    print(f"Error processing audio: {e}")
                    continue
                
                # Clear the queue after processing
                while not self.audio_queue.empty():
                    self.audio_queue.get()
                
        finally:
            self.stop_listening()
    
    async def memory_voice_interaction(self, duration: int = 60):
        """
        Start a voice interaction session with memory for a specified duration.
        
        Args:
            duration (int): Duration of the session in seconds
        """
        print(f"Starting memory-enabled voice interaction for {duration} seconds.")
        print(f"Say '{self.wake_word}' to activate the assistant.")
        
        await self.continuous_listen_with_memory(duration)
        
        print("Voice interaction session ended.")
        
    def show_memory(self):
        """Display the agent's current memory"""
        print("\n=== AGENT MEMORY ===")
        
        print("\n## User Preferences:")
        for key, value in self.memory["user_preferences"].items():
            print(f"- {key}: {value}")
        
        print("\n## Important Topics:")
        for topic, details in self.memory["important_topics"].items():
            print(f"- {topic}: {details['description']}")
        
        print("\n## Reminders:")
        for reminder in self.memory["reminders"]:
            status = "✓" if reminder["completed"] else "○"
            print(f"- [{status}] {reminder['text']} (created: {reminder['created_at']})")
        
        print("\n## Recent Conversations:")
        for entry in self.memory["conversation_history"][-5:]:  # Show last 5
            print(f"- {entry['timestamp']}: {entry['summary']}")
        
        print("\n=====================")


if __name__ == "__main__":
    # Example usage
    agent = MemoryVoiceAgent(
        name="Memory Assistant",
        instructions="""You are a helpful voice assistant with memory capabilities.
        You can remember important information about the user and topics they care about.
        Keep your responses concise and conversational.
        If you notice preferences, important facts, or reminders, you should remember them.
        """,
        model="gpt-4.1-nano",
        voice_id="nova",
        wake_word="hey keke"
    )
    
    # Run the memory-enabled voice interaction
    asyncio.run(agent.memory_voice_interaction(duration=300))  # Run for 5 minutes 