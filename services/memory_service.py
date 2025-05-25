import json
import time
import os
import asyncio
import threading
from typing import Dict, List, Any, Optional
from pydantic import BaseModel, Field
from datetime import datetime


class MemoryConfig(BaseModel):
    """Configuration for memory service"""
    memory_file: str = "agent_memory.json"
    auto_save: bool = True
    max_processed_items: int = 100
    max_raw_transcripts: int = 1000
    processing_interval: int = 60  # seconds


class MemoryData(BaseModel):
    """Structure for agent memory data"""
    user_profiles: Dict[str, Any] = Field(default_factory=dict)
    entities: Dict[str, Any] = Field(default_factory=dict)
    key_topics: Dict[str, Any] = Field(default_factory=dict)
    timeline: List[Dict[str, Any]] = Field(default_factory=list)
    relationships: Dict[str, Any] = Field(default_factory=dict)
    projects: Dict[str, Any] = Field(default_factory=dict)
    pending_extraction: List[Dict[str, Any]] = Field(default_factory=list)
    processed_transcriptions: List[Dict[str, Any]] = Field(default_factory=list)
    raw_transcripts: List[Dict[str, Any]] = Field(default_factory=list)


class MemoryService:
    """
    Service for handling agent memory management, including storing conversations,
    extracting insights, and maintaining knowledge about users and topics.
    """
    
    def __init__(self, config: MemoryConfig = None):
        self.config = config or MemoryConfig()
        self.memory = MemoryData()
        
        # Background processing
        self.processing_thread = None
        self.should_process = False
        
        # Load existing memory
        self._load_memory()
    
    def _load_memory(self) -> bool:
        """
        Load memory from file if it exists.
        
        Returns:
            bool: True if memory was loaded successfully
        """
        if os.path.exists(self.config.memory_file):
            try:
                with open(self.config.memory_file, 'r') as f:
                    data = json.load(f)
                self.memory = MemoryData(**data)
                print(f"Loaded memory from {self.config.memory_file}")
                return True
            except Exception as e:
                print(f"Error loading memory: {e}")
                return False
        return False
    
    def save_memory(self) -> bool:
        """
        Save memory to file.
        
        Returns:
            bool: True if memory was saved successfully
        """
        try:
            with open(self.config.memory_file, 'w') as f:
                json.dump(self.memory.dict(), f, indent=2)
            print(f"Saved memory to {self.config.memory_file}")
            return True
        except Exception as e:
            print(f"Error saving memory: {e}")
            return False
    
    def add_raw_transcript(self, text: str, metadata: Dict[str, Any] = None) -> None:
        """
        Add raw transcript to memory with timestamp.
        
        Args:
            text: Transcript text
            metadata: Optional metadata about the transcript
        """
        timestamp = datetime.now().isoformat()
        
        transcript_entry = {
            "timestamp": timestamp,
            "text": text,
            "metadata": metadata or {}
        }
        
        # Add to raw transcripts (always preserved)
        self.memory.raw_transcripts.append(transcript_entry)
        
        # Add to pending extraction queue
        self.memory.pending_extraction.append({
            "timestamp": timestamp,
            "transcription": text,
            "processed": False,
            "metadata": metadata or {}
        })
        
        # Limit raw transcripts to prevent unlimited growth
        if len(self.memory.raw_transcripts) > self.config.max_raw_transcripts:
            self.memory.raw_transcripts = self.memory.raw_transcripts[-self.config.max_raw_transcripts:]
        
        # Auto-save if enabled
        if self.config.auto_save:
            self.save_memory()
    
    def get_pending_extractions(self) -> List[Dict[str, Any]]:
        """
        Get unprocessed extractions.
        
        Returns:
            List of unprocessed extraction items
        """
        return [item for item in self.memory.pending_extraction if not item.get("processed", False)]
    
    def mark_extractions_processed(self, processed_items: List[Dict[str, Any]]) -> None:
        """
        Mark extraction items as processed.
        
        Args:
            processed_items: List of items that have been processed
        """
        # Mark items as processed
        for item in processed_items:
            item["processed"] = True
        
        # Move to processed list
        self.memory.processed_transcriptions.extend(processed_items)
        
        # Remove processed items from pending
        self.memory.pending_extraction = [
            item for item in self.memory.pending_extraction 
            if not item.get("processed", False)
        ]
        
        # Limit processed transcriptions
        if len(self.memory.processed_transcriptions) > self.config.max_processed_items:
            self.memory.processed_transcriptions = self.memory.processed_transcriptions[-self.config.max_processed_items:]
        
        # Auto-save if enabled
        if self.config.auto_save:
            self.save_memory()
    
    def update_knowledge(self, extracted_info: Dict[str, Any], context: str = "") -> None:
        """
        Update knowledge base with extracted information.
        
        Args:
            extracted_info: Dictionary containing extracted information
            context: Context or summary for the extraction
        """
        timestamp = datetime.now().isoformat()
        
        # Update people information
        people = extracted_info.get("people", {})
        if isinstance(people, dict):
            for person, info in people.items():
                if person not in self.memory.user_profiles:
                    self.memory.user_profiles[person] = {
                        "first_seen": timestamp,
                        "mentions": [],
                        "traits": {}
                    }
                
                # Add mention
                self.memory.user_profiles[person]["mentions"].append({
                    "timestamp": timestamp,
                    "context": context
                })
                
                # Update traits
                if isinstance(info, dict):
                    self.memory.user_profiles[person]["traits"].update(info)
                elif isinstance(info, str):
                    self.memory.user_profiles[person]["description"] = info
        
        # Update entities
        entities = extracted_info.get("entities", {})
        if isinstance(entities, dict):
            for entity, info in entities.items():
                if entity not in self.memory.entities:
                    self.memory.entities[entity] = {
                        "first_seen": timestamp,
                        "mentions": [],
                        "details": {}
                    }
                
                self.memory.entities[entity]["mentions"].append({
                    "timestamp": timestamp,
                    "context": context
                })
                
                if isinstance(info, dict):
                    self.memory.entities[entity]["details"].update(info)
                elif isinstance(info, str):
                    self.memory.entities[entity]["description"] = info
        
        # Update topics
        topics = extracted_info.get("topics", {})
        if topics:
            if isinstance(topics, list):
                topics = {topic: {"mentioned": timestamp} for topic in topics if isinstance(topic, str)}
            
            for topic, details in topics.items():
                if topic not in self.memory.key_topics:
                    self.memory.key_topics[topic] = {
                        "first_seen": timestamp,
                        "mentions": [],
                        "details": {}
                    }
                
                self.memory.key_topics[topic]["mentions"].append({
                    "timestamp": timestamp,
                    "context": context
                })
                
                if isinstance(details, dict):
                    self.memory.key_topics[topic]["details"].update(details)
        
        # Add events to timeline
        events = extracted_info.get("events", [])
        if events:
            if isinstance(events, list):
                for event in events:
                    if isinstance(event, str):
                        self.memory.timeline.append({
                            "timestamp": timestamp,
                            "description": event,
                            "context": context
                        })
                    elif isinstance(event, dict):
                        event_entry = {
                            "timestamp": timestamp,
                            "context": context
                        }
                        event_entry.update(event)
                        self.memory.timeline.append(event_entry)
        
        # Update projects
        projects = extracted_info.get("projects", {})
        if projects:
            if isinstance(projects, list):
                projects = {project: {"mentioned": timestamp} for project in projects}
            
            for project, details in projects.items():
                if project not in self.memory.projects:
                    self.memory.projects[project] = {
                        "first_seen": timestamp,
                        "mentions": [],
                        "details": {}
                    }
                
                self.memory.projects[project]["mentions"].append({
                    "timestamp": timestamp,
                    "context": context
                })
                
                if isinstance(details, dict):
                    self.memory.projects[project]["details"].update(details)
        
        # Update relationships
        relationships = extracted_info.get("relationships", {})
        if relationships:
            if isinstance(relationships, list):
                for relationship in relationships:
                    if isinstance(relationship, dict) and "entities" in relationship:
                        entities = relationship["entities"]
                        if len(entities) >= 2:
                            rel_key = "-".join(sorted(entities))
                            if rel_key not in self.memory.relationships:
                                self.memory.relationships[rel_key] = {
                                    "entities": entities,
                                    "first_seen": timestamp,
                                    "mentions": []
                                }
                            
                            mention = {"timestamp": timestamp, "context": context}
                            mention.update({k: v for k, v in relationship.items() if k != "entities"})
                            self.memory.relationships[rel_key]["mentions"].append(mention)
            else:
                for rel_key, rel_info in relationships.items():
                    if rel_key not in self.memory.relationships:
                        self.memory.relationships[rel_key] = {
                            "first_seen": timestamp,
                            "mentions": []
                        }
                    
                    if isinstance(rel_info, dict):
                        for key, value in rel_info.items():
                            if key != "mentions":
                                self.memory.relationships[rel_key][key] = value
                    
                    self.memory.relationships[rel_key]["mentions"].append({
                        "timestamp": timestamp,
                        "context": context
                    })
        
        # Auto-save if enabled
        if self.config.auto_save:
            self.save_memory()
    
    def search_memory(self, query: str, category: str = None) -> Dict[str, Any]:
        """
        Search memory for information related to a query.
        
        Args:
            query: Search query
            category: Optional category to search in (people, entities, topics, etc.)
            
        Returns:
            Dictionary with search results
        """
        query_lower = query.lower()
        results = {}
        
        categories_to_search = [category] if category else [
            "user_profiles", "entities", "key_topics", "projects", "relationships"
        ]
        
        for cat in categories_to_search:
            if cat == "user_profiles":
                results["people"] = self._search_in_dict(self.memory.user_profiles, query_lower)
            elif cat == "entities":
                results["entities"] = self._search_in_dict(self.memory.entities, query_lower)
            elif cat == "key_topics":
                results["topics"] = self._search_in_dict(self.memory.key_topics, query_lower)
            elif cat == "projects":
                results["projects"] = self._search_in_dict(self.memory.projects, query_lower)
            elif cat == "relationships":
                results["relationships"] = self._search_in_dict(self.memory.relationships, query_lower)
        
        # Search timeline
        if not category or category == "timeline":
            timeline_results = []
            for event in self.memory.timeline:
                if (query_lower in event.get("description", "").lower() or 
                    query_lower in event.get("context", "").lower()):
                    timeline_results.append(event)
            results["timeline"] = timeline_results
        
        return results
    
    def _search_in_dict(self, data_dict: Dict, query: str) -> Dict[str, Any]:
        """Helper method to search within a dictionary"""
        results = {}
        for key, value in data_dict.items():
            if (query in key.lower() or 
                query in str(value).lower()):
                results[key] = value
        return results
    
    def get_memory_stats(self) -> Dict[str, int]:
        """
        Get statistics about the memory contents.
        
        Returns:
            Dictionary with memory statistics
        """
        return {
            "people": len(self.memory.user_profiles),
            "entities": len(self.memory.entities),
            "topics": len(self.memory.key_topics),
            "projects": len(self.memory.projects),
            "relationships": len(self.memory.relationships),
            "timeline_events": len(self.memory.timeline),
            "raw_transcripts": len(self.memory.raw_transcripts),
            "pending_extractions": len(self.get_pending_extractions()),
            "processed_transcriptions": len(self.memory.processed_transcriptions)
        }
    
    def start_background_processing(self, processor_func):
        """
        Start background processing of pending extractions.
        
        Args:
            processor_func: Function that processes pending extractions
        """
        if self.processing_thread and self.processing_thread.is_alive():
            print("Background processing already running")
            return
        
        self.should_process = True
        self.processing_thread = threading.Thread(
            target=self._background_processing_loop,
            args=(processor_func,)
        )
        self.processing_thread.daemon = True
        self.processing_thread.start()
        print("Started background memory processing")
    
    def stop_background_processing(self):
        """Stop background processing"""
        self.should_process = False
        if self.processing_thread:
            self.processing_thread.join(timeout=2)
        print("Stopped background memory processing")
    
    def _background_processing_loop(self, processor_func):
        """Background processing loop"""
        while self.should_process:
            pending = self.get_pending_extractions()
            if pending:
                try:
                    asyncio.run(processor_func(pending))
                except Exception as e:
                    print(f"Error in background processing: {e}")
            
            # Wait for next processing interval
            for _ in range(self.config.processing_interval):
                if not self.should_process:
                    break
                time.sleep(1) 