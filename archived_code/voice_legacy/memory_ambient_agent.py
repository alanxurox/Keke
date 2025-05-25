import asyncio
import time
import json
import os
import threading
import queue
import sounddevice as sd
import numpy as np
from typing import List, Dict, Any, Optional, Set
from continuous_voice_agent import ContinuousVoiceAgent
from agents import TResponseInputItem, Tool
from utils.audio_utils import play_beep
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings

class MemoryAmbientAgent(ContinuousVoiceAgent):
    """
    An ambient agent that passively listens to conversations and automatically
    extracts and stores important information in a knowledge base.
    """
    def __init__(
        self, 
        name: str, 
        instructions: str, 
        model: str = "gpt-4.1-nano", 
        output_type: type = None, 
        tools: List[Tool] = None,
        voice_id: str = "alloy",
        vad_threshold: float = 0.2,
        silence_duration: float = 1.5,
        memory_file: str = "ambient_memory.json",
        knowledge_base_dir: str = "knowledge_base/Ambient",
        auto_save_memory: bool = True,
        passive_mode: bool = True,
        memory_interval: int = 60  # Process memory every minute
    ):
        super().__init__(
            name=name,
            instructions=instructions,
            model=model,
            output_type=output_type,
            tools=tools or [],
            voice_id=voice_id,
            wake_word="",  # No wake word in ambient mode
            vad_threshold=vad_threshold,
            silence_duration=silence_duration
        )
        
        # Memory system
        self.memory_file = memory_file
        self.knowledge_base_dir = knowledge_base_dir
        self.auto_save_memory = auto_save_memory
        self.passive_mode = passive_mode
        self.memory_interval = memory_interval
        
        # Create knowledge base directory if it doesn't exist
        os.makedirs(self.knowledge_base_dir, exist_ok=True)
        
        # Initialize memory structure
        self.memory = {
            "user_profiles": {},            # Information about people
            "entities": {},                 # Organizations, places, etc.
            "key_topics": {},               # Important topics discussed
            "timeline": [],                 # Chronological events
            "relationships": {},            # Connections between entities
            "projects": {},                 # Work projects mentioned
            "pending_extraction": [],       # Raw transcriptions awaiting processing
            "processed_transcriptions": [], # Tracking processed segments
            "raw_transcripts": []           # Full, unprocessed transcripts (always preserved)
        }
        
        # Vector store for semantic search of memories
        self.vector_store = None
        self._initialize_vector_store()
        
        # Load existing memory if it exists
        self._load_memory()
        
        # Flag to control background processing
        self.should_process = True
        
        # Thread for background memory processing
        self.memory_thread = None
    
    def _initialize_vector_store(self):
        """Initialize the vector store for semantic search"""
        try:
            # Check if we have existing embeddings
            if os.path.exists(os.path.join(self.knowledge_base_dir, "faiss_index")):
                # Load existing vector store
                self.vector_store = FAISS.load_local(
                    folder_path=self.knowledge_base_dir,
                    embeddings=OpenAIEmbeddings(),
                    index_name="faiss_index"
                )
                print("Loaded existing vector store for knowledge base")
            else:
                # Create a new vector store with an initial empty document
                self.vector_store = FAISS.from_documents(
                    documents=[Document(page_content="Ambient memory system initialization")],
                    embedding=OpenAIEmbeddings()
                )
                # Save the empty vector store
                self.vector_store.save_local(self.knowledge_base_dir, index_name="faiss_index")
                print("Created new vector store for knowledge base")
        except Exception as e:
            print(f"Error initializing vector store: {e}")
            # Fall back to a simpler solution
            self.vector_store = None
    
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
    
    def start_ambient_monitoring(self, duration=None):
        """
        Start ambient monitoring of conversations.
        
        Args:
            duration: Optional duration in seconds, or None for indefinite
        """
        print(f"Starting ambient monitoring{' for ' + str(duration) + ' seconds' if duration else ''}")
        print("Listening to conversations in the background...")
        
        # Start ambient listening
        self.start_ambient_listening()
        
        # Start memory processing thread
        self.should_process = True
        self.memory_thread = threading.Thread(target=self._background_memory_processing)
        self.memory_thread.daemon = True
        self.memory_thread.start()
        
        # If duration specified, run for that time
        if duration:
            time.sleep(duration)
            self.stop_ambient_monitoring()
    
    def stop_ambient_monitoring(self):
        """Stop ambient monitoring and processing"""
        print("Stopping ambient monitoring...")
        self.is_listening = False
        self.should_process = False
        
        # Process any remaining transcriptions
        if self.memory["pending_extraction"]:
            asyncio.run(self._process_pending_extractions())
        
        # Save memory
        self._save_memory()
        
        print("Ambient monitoring stopped.")
    
    def _background_memory_processing(self):
        """Background thread for processing memory at regular intervals"""
        while self.should_process:
            # Process any pending extractions
            if self.memory["pending_extraction"]:
                asyncio.run(self._process_pending_extractions())
            
            # Wait for the next processing interval
            for _ in range(self.memory_interval):
                if not self.should_process:
                    break
                time.sleep(1)
    
    async def _process_ambient_speech(self, transcription):
        """
        Process transcribed speech from ambient listening mode.
        
        Args:
            transcription: Transcribed text from ambient audio
        """
        # Always add to raw transcripts with timestamp (never deleted)
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        self.memory["raw_transcripts"].append({
            "timestamp": timestamp,
            "text": transcription
        })
        
        # Add to pending extraction queue
        self.memory["pending_extraction"].append({
            "timestamp": timestamp,
            "transcription": transcription,
            "processed": False
        })
        
        print(f"Captured conversation: {transcription[:50]}..." if len(transcription) > 50 else transcription)
        
        # If we have too many pending extractions, process them
        if len(self.memory["pending_extraction"]) >= 5:
            await self._process_pending_extractions()
    
    async def _process_pending_extractions(self):
        """Process any pending extractions in the queue"""
        if not self.memory["pending_extraction"]:
            return
        
        # Get unprocessed extractions
        unprocessed = [item for item in self.memory["pending_extraction"] 
                      if not item["processed"]]
        
        if not unprocessed:
            return
        
        # Combine multiple small transcriptions if they're close in time
        combined_text = "\n".join([item["transcription"] for item in unprocessed])
        
        # Create a prompt to analyze the conversation for important topics
        analysis_prompt = f"""
        Analyze this conversation snippet and extract important information:
        
        CONVERSATION:
        {combined_text}
        
        Extract the following in valid JSON format:
        1. People mentioned (names, roles, characteristics)
        2. Organizations or places mentioned
        3. Key topics discussed
        4. Important dates or events
        5. Projects or tasks mentioned
        6. Relationships between people or entities
        7. A concise summary (2-3 sentences)
        
        Format your response as valid JSON with these keys: 
        "people", "entities", "topics", "events", "projects", "relationships", "summary"
        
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
                memory_updates = json.loads(json_str)
                
                # Update memory with extracted information
                await self._update_knowledge_base(memory_updates, combined_text)
                
                # Mark these extractions as processed
                for item in unprocessed:
                    item["processed"] = True
                
                # Move processed items to the processed list
                self.memory["processed_transcriptions"].extend(unprocessed)
                self.memory["pending_extraction"] = [
                    item for item in self.memory["pending_extraction"] 
                    if not item["processed"]
                ]
                
                # Limit the number of processed transcriptions
                if len(self.memory["processed_transcriptions"]) > 100:
                    self.memory["processed_transcriptions"] = self.memory["processed_transcriptions"][-100:]
                
                # Auto-save memory if enabled
                if self.auto_save_memory:
                    self._save_memory()
                    
        except Exception as e:
            print(f"Error processing extraction: {e}")
    
    async def _update_knowledge_base(self, extracted_info, raw_text):
        """
        Update the knowledge base with extracted information.
        
        Args:
            extracted_info: Dictionary of extracted information
            raw_text: The raw conversation text
        """
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        
        # Update people information
        people = extracted_info.get("people", {})
        if isinstance(people, dict):
            for person, info in people.items():
                if person not in self.memory["user_profiles"]:
                    self.memory["user_profiles"][person] = {
                        "first_seen": timestamp,
                        "mentions": [],
                        "traits": {}
                    }
                
                # Add this mention
                self.memory["user_profiles"][person]["mentions"].append({
                    "timestamp": timestamp,
                    "context": extracted_info.get("summary", "")
                })
                
                # Update traits if info is a dictionary
                if isinstance(info, dict):
                    self.memory["user_profiles"][person]["traits"].update(info)
                elif isinstance(info, str):
                    # If it's a string, add as a general description
                    self.memory["user_profiles"][person]["description"] = info
        
        # Update entities
        entities = extracted_info.get("entities", {})
        if isinstance(entities, dict):
            for entity, info in entities.items():
                if entity not in self.memory["entities"]:
                    self.memory["entities"][entity] = {
                        "first_seen": timestamp,
                        "mentions": [],
                        "details": {}
                    }
                
                # Add this mention
                self.memory["entities"][entity]["mentions"].append({
                    "timestamp": timestamp,
                    "context": extracted_info.get("summary", "")
                })
                
                # Update details
                if isinstance(info, dict):
                    self.memory["entities"][entity]["details"].update(info)
                elif isinstance(info, str):
                    self.memory["entities"][entity]["description"] = info
        
        # Update key topics
        topics = extracted_info.get("topics", {})
        if isinstance(topics, dict) or isinstance(topics, list):
            if isinstance(topics, list):
                # Convert list to dict for consistent handling
                topics_dict = {}
                for topic in topics:
                    if isinstance(topic, str):
                        topics_dict[topic] = {"mentioned": timestamp}
                    elif isinstance(topic, dict) and "name" in topic:
                        topics_dict[topic["name"]] = topic
                topics = topics_dict
                
            for topic, details in topics.items():
                if topic not in self.memory["key_topics"]:
                    self.memory["key_topics"][topic] = {
                        "first_seen": timestamp,
                        "mentions": [],
                        "details": {}
                    }
                
                # Add this mention
                self.memory["key_topics"][topic]["mentions"].append({
                    "timestamp": timestamp,
                    "context": extracted_info.get("summary", "")
                })
                
                # Update details
                if isinstance(details, dict):
                    self.memory["key_topics"][topic]["details"].update(details)
        
        # Add to timeline
        events = extracted_info.get("events", [])
        if events:
            if isinstance(events, list):
                for event in events:
                    if isinstance(event, str):
                        self.memory["timeline"].append({
                            "timestamp": timestamp,
                            "description": event,
                            "context": extracted_info.get("summary", "")
                        })
                    elif isinstance(event, dict) and "description" in event:
                        event_entry = {
                            "timestamp": timestamp,
                            "description": event["description"],
                            "context": extracted_info.get("summary", "")
                        }
                        # Add any other fields from the event
                        for key, value in event.items():
                            if key != "description":
                                event_entry[key] = value
                        self.memory["timeline"].append(event_entry)
            elif isinstance(events, dict):
                for event_name, event_details in events.items():
                    self.memory["timeline"].append({
                        "timestamp": timestamp,
                        "name": event_name,
                        "description": event_details if isinstance(event_details, str) else json.dumps(event_details),
                        "context": extracted_info.get("summary", "")
                    })
        
        # Update projects
        projects = extracted_info.get("projects", {})
        if isinstance(projects, dict) or isinstance(projects, list):
            if isinstance(projects, list):
                # Convert list to dict for consistent handling
                projects_dict = {}
                for project in projects:
                    if isinstance(project, str):
                        projects_dict[project] = {"mentioned": timestamp}
                    elif isinstance(project, dict) and "name" in project:
                        projects_dict[project["name"]] = project
                projects = projects_dict
                
            for project, details in projects.items():
                if project not in self.memory["projects"]:
                    self.memory["projects"][project] = {
                        "first_seen": timestamp,
                        "mentions": [],
                        "details": {}
                    }
                
                # Add this mention
                self.memory["projects"][project]["mentions"].append({
                    "timestamp": timestamp,
                    "context": extracted_info.get("summary", "")
                })
                
                # Update details
                if isinstance(details, dict):
                    self.memory["projects"][project]["details"].update(details)
        
        # Update relationships
        relationships = extracted_info.get("relationships", {})
        if isinstance(relationships, dict) or isinstance(relationships, list):
            if isinstance(relationships, list):
                # Convert list to dict for consistent handling
                for relationship in relationships:
                    if isinstance(relationship, dict) and "entities" in relationship and "type" in relationship:
                        entities = relationship["entities"]
                        if len(entities) >= 2:
                            rel_key = "-".join(sorted(entities))
                            if rel_key not in self.memory["relationships"]:
                                self.memory["relationships"][rel_key] = {
                                    "entities": entities,
                                    "type": relationship["type"],
                                    "first_seen": timestamp,
                                    "mentions": []
                                }
                            
                            self.memory["relationships"][rel_key]["mentions"].append({
                                "timestamp": timestamp,
                                "context": extracted_info.get("summary", "")
                            })
            else:
                for rel_key, rel_info in relationships.items():
                    if rel_key not in self.memory["relationships"]:
                        self.memory["relationships"][rel_key] = {
                            "first_seen": timestamp,
                            "mentions": []
                        }
                    
                    # Add relationship info
                    if isinstance(rel_info, dict):
                        for key, value in rel_info.items():
                            if key != "mentions":
                                self.memory["relationships"][rel_key][key] = value
                    
                    # Add this mention
                    self.memory["relationships"][rel_key]["mentions"].append({
                        "timestamp": timestamp,
                        "context": extracted_info.get("summary", "")
                    })
        
        # Add to vector store for semantic search if available
        if self.vector_store:
            summary = extracted_info.get("summary", "")
            if summary:
                # Create document with metadata
                document = Document(
                    page_content=raw_text,
                    metadata={
                        "timestamp": timestamp,
                        "summary": summary,
                        "people": list(extracted_info.get("people", {}).keys()),
                        "entities": list(extracted_info.get("entities", {}).keys()),
                        "topics": list(extracted_info.get("topics", {}).keys()),
                        "type": "conversation"
                    }
                )
                
                # Add to vector store
                self.vector_store.add_documents([document])
                
                # Save updated vector store
                self.vector_store.save_local(self.knowledge_base_dir, index_name="faiss_index")
    
    async def query_knowledge(self, query: str) -> Dict:
        """
        Query the knowledge base for information.
        
        Args:
            query: The query string
            
        Returns:
            Dict with relevant information
        """
        # Start with basic memory stats
        result = {
            "people_known": len(self.memory["user_profiles"]),
            "entities_known": len(self.memory["entities"]),
            "topics_tracked": len(self.memory["key_topics"]),
            "events_recorded": len(self.memory["timeline"]),
            "projects_tracked": len(self.memory["projects"]),
            "relationships_known": len(self.memory["relationships"]),
            "results": []
        }
        
        # If we have a vector store, perform semantic search
        if self.vector_store:
            # Search for relevant memories
            search_results = self.vector_store.similarity_search(
                query=query,
                k=5  # Return top 5 results
            )
            
            # Add search results
            for doc in search_results:
                result["results"].append({
                    "content": doc.page_content,
                    "metadata": doc.metadata
                })
        
        # Create a prompt to answer the query based on the memory
        query_prompt = f"""
        Use the knowledge base to answer this query: "{query}"
        
        Knowledge base summary:
        - People known: {result["people_known"]}
        - Entities tracked: {result["entities_known"]}
        - Topics: {list(self.memory["key_topics"].keys())}
        - Projects: {list(self.memory["projects"].keys())}
        
        Relevant information:
        {json.dumps(result["results"], indent=2)}
        
        User profiles:
        {json.dumps(self.memory["user_profiles"], indent=2)}
        
        Answer the query concisely based on this information.
        """
        
        # Use the agent to answer the query
        self.chat_history.append({"role": "user", "content": query_prompt})
        answer = await self.run(query_prompt)
        
        # Add the answer to the result
        result["answer"] = answer
        
        return result
    
    def show_knowledge_stats(self):
        """Display statistics about the knowledge base"""
        print("\n=== AMBIENT KNOWLEDGE BASE STATS ===")
        print(f"People tracked: {len(self.memory['user_profiles'])}")
        print(f"Entities tracked: {len(self.memory['entities'])}")
        print(f"Key topics: {len(self.memory['key_topics'])}")
        print(f"Timeline events: {len(self.memory['timeline'])}")
        print(f"Projects tracked: {len(self.memory['projects'])}")
        print(f"Relationships tracked: {len(self.memory['relationships'])}")
        print(f"Raw conversations processed: {len(self.memory['processed_transcriptions'])}")
        print(f"Raw transcripts stored: {len(self.memory['raw_transcripts'])}")
        print(f"Pending extractions: {len(self.memory['pending_extraction'])}")
        
        # Show most recent topics
        if self.memory["key_topics"]:
            print("\nRecent topics:")
            topics = list(self.memory["key_topics"].items())
            topics.sort(key=lambda x: x[1]["mentions"][-1]["timestamp"] if x[1]["mentions"] else "", reverse=True)
            for topic, details in topics[:5]:
                print(f"- {topic}")
        
        # Show most mentioned people
        if self.memory["user_profiles"]:
            print("\nMost mentioned people:")
            people = list(self.memory["user_profiles"].items())
            people.sort(key=lambda x: len(x[1]["mentions"]), reverse=True)
            for person, details in people[:5]:
                print(f"- {person} ({len(details['mentions'])} mentions)")
        
        print("\n===================================")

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
    
    def _listen_thread_func(self):
        """Thread function that continuously records audio and adds it to the queue"""
        try:
            # Define the callback function for the audio stream
            def callback(indata, frames, time, status):
                self.audio_queue.put(indata.copy())
            
            # Set up and start the audio stream
            stream = sd.InputStream(
                samplerate=24000,
                channels=1,
                callback=callback,
                blocksize=2400,  # 0.1 seconds of audio at 24000 Hz
                dtype="float32"
            )
            
            with stream:
                print("Ambient listening started...")
                while self.is_listening:
                    sd.sleep(100)  # Sleep for 100ms
        except Exception as e:
            print(f"Error in listening thread: {e}")
            self.is_listening = False
    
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
                    chunk = self.audio_queue.get()
                    audio_chunks.append(chunk)
                    # Show instant feedback on each chunk
                    chunk_energy = np.mean(np.abs(chunk))
                    if chunk_energy > 0.005:  # Very low threshold for debugging
                        dots = "." * int(chunk_energy * 200)
                        print(f"\rDetecting sound: {dots}", end="", flush=True)
                else:
                    time.sleep(0.1)
            
            if not audio_chunks or len(audio_chunks) < 10:  # Less than 1 second of audio
                continue
                
            # Combine audio chunks
            audio_data = np.concatenate(audio_chunks, axis=0)
            
            # Calculate audio energy
            audio_energy = np.mean(np.abs(audio_data))
            
            # Display audio energy level to provide feedback
            energy_bar = "▓" * int(audio_energy * 100)
            print(f"\rAudio level: {energy_bar:<20} [{audio_energy:.4f}]", end="", flush=True)
            
            # EXTREMELY low threshold for background conversations - use 0.005 for testing
            if audio_energy > 0.005:  # Reduced from 0.8 * vad_threshold to fixed tiny value
                print(f"\nDetected speech! Processing...")
                try:
                    # Convert speech to text without requiring wake word
                    transcription = self.speech_to_text(audio_data)
                    
                    if transcription:  # Any text is good for testing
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
    agent = MemoryAmbientAgent(
        name="Ambient Assistant",
        instructions="""You are an ambient knowledge assistant that listens to conversations
        and extracts important information automatically. You work silently in the background
        and help organize knowledge without interrupting the natural flow of conversation.""",
        model="gpt-4.1-nano",
        voice_id="nova"
    )
    
    # Run the ambient monitoring for 5 minutes
    agent.start_ambient_monitoring(duration=300) 