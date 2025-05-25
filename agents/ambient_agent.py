import asyncio
import json
from typing import List, Optional, Dict, Any
from base_agent import BaseAgent
from agents import TResponseInputItem, Tool
from services import (
    VoiceService, VoiceConfig,
    MemoryService, MemoryConfig, 
    VectorStoreService, VectorStoreConfig
)


class AmbientAgent(BaseAgent):
    """
    An ambient agent that passively listens to conversations and automatically
    extracts and stores important information using the service layer architecture.
    """
    
    def __init__(
        self, 
        name: str, 
        instructions: str, 
        model: str = "gpt-4.1-nano", 
        output_type: type = None, 
        tools: List[Tool] = None,
        voice_config: VoiceConfig = None,
        memory_config: MemoryConfig = None,
        vector_config: VectorStoreConfig = None,
        passive_mode: bool = True
    ):
        super().__init__(
            name=name,
            instructions=instructions,
            model=model,
            output_type=output_type,
            tools=tools or []
        )
        
        # Initialize services
        self.voice_service = VoiceService(voice_config)
        self.memory_service = MemoryService(memory_config)
        self.vector_service = VectorStoreService(vector_config)
        
        # Ambient monitoring state
        self.is_monitoring = False
        self.passive_mode = passive_mode
        
        # Start background memory processing
        self.memory_service.start_background_processing(self._process_extractions)
    
    def start_ambient_monitoring(self, duration: Optional[int] = None):
        """
        Start ambient monitoring of conversations.
        
        Args:
            duration: Optional duration in seconds, or None for indefinite monitoring
        """
        if self.is_monitoring:
            print("Ambient monitoring already active")
            return
        
        self.is_monitoring = True
        
        print(f"Starting ambient monitoring{' for ' + str(duration) + ' seconds' if duration else ''}")
        print("Passively listening to conversations...")
        
        # Define callback for ambient speech detection
        def on_ambient_speech(transcription: str):
            """Callback for ambient speech detection"""
            if self.passive_mode:
                # In passive mode, just store the transcription for processing
                self.memory_service.add_raw_transcript(
                    text=transcription,
                    metadata={"mode": "ambient", "passive": True}
                )
                print(f"Captured: {transcription[:50]}..." if len(transcription) > 50 else transcription)
            else:
                # In active mode, could potentially respond
                self.memory_service.add_raw_transcript(
                    text=transcription,
                    metadata={"mode": "ambient", "passive": False}
                )
        
        # Start continuous listening
        try:
            self.voice_service.start_continuous_listening(on_ambient_speech)
            
            # If duration specified, run for that time
            if duration:
                asyncio.run(asyncio.sleep(duration))
                self.stop_ambient_monitoring()
            else:
                # Keep monitoring until stopped
                print("Monitoring indefinitely... Press Ctrl+C to stop.")
                while self.is_monitoring:
                    asyncio.run(asyncio.sleep(0.1))
                    
        except KeyboardInterrupt:
            print("\nAmbient monitoring interrupted by user.")
        except Exception as e:
            print(f"Error in ambient monitoring: {e}")
        finally:
            if self.is_monitoring:
                self.stop_ambient_monitoring()
    
    def stop_ambient_monitoring(self):
        """Stop ambient monitoring and process any remaining data"""
        if not self.is_monitoring:
            return
        
        self.is_monitoring = False
        
        print("Stopping ambient monitoring...")
        
        # Stop voice service
        self.voice_service.stop_continuous_listening()
        
        # Process any remaining extractions
        pending = self.memory_service.get_pending_extractions()
        if pending:
            print(f"Processing {len(pending)} remaining transcriptions...")
            asyncio.run(self._process_extractions(pending))
        
        # Stop background processing
        self.memory_service.stop_background_processing()
        
        # Save memory
        self.memory_service.save_memory()
        
        print("Ambient monitoring stopped.")
    
    async def _process_extractions(self, pending_items: List[Dict[str, Any]]):
        """
        Process pending extractions to extract knowledge.
        
        Args:
            pending_items: List of pending extraction items
        """
        if not pending_items:
            return
        
        # Combine transcriptions for processing
        combined_text = "\n".join([item["transcription"] for item in pending_items])
        
        # Create analysis prompt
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
        
        try:
            # Use the agent to analyze the conversation
            result = await self.run(analysis_prompt)
            
            # Parse JSON response
            json_start = result.find('{')
            json_end = result.rfind('}') + 1
            
            if json_start >= 0 and json_end > json_start:
                json_str = result[json_start:json_end]
                extracted_info = json.loads(json_str)
                
                # Update memory with extracted information
                context = extracted_info.get("summary", "")
                self.memory_service.update_knowledge(extracted_info, context)
                
                # Add to vector store for semantic search
                if context:
                    metadata = {
                        "timestamp": pending_items[0].get("timestamp", ""),
                        "summary": context,
                        "people": list(extracted_info.get("people", {}).keys()),
                        "entities": list(extracted_info.get("entities", {}).keys()),
                        "topics": list(extracted_info.get("topics", {}).keys()),
                        "type": "conversation"
                    }
                    
                    self.vector_service.add_document(combined_text, metadata)
                
                # Mark items as processed
                self.memory_service.mark_extractions_processed(pending_items)
                
                print(f"Processed and extracted knowledge from {len(pending_items)} transcriptions")
                
        except Exception as e:
            print(f"Error processing extractions: {e}")
    
    async def query_knowledge(self, query: str, include_vector_search: bool = True) -> Dict[str, Any]:
        """
        Query the accumulated knowledge base.
        
        Args:
            query: Search query
            include_vector_search: Whether to include semantic vector search
        
        Returns:
            Dictionary with search results
        """
        results = {
            "memory_search": {},
            "vector_search": [],
            "query": query
        }
        
        # Search memory
        memory_results = self.memory_service.search_memory(query)
        results["memory_search"] = memory_results
        
        # Search vector store if requested
        if include_vector_search:
            vector_results = self.vector_service.search_with_scores(query, k=5)
            results["vector_search"] = vector_results
        
        return results
    
    def get_knowledge_stats(self) -> Dict[str, Any]:
        """
        Get statistics about the accumulated knowledge.
        
        Returns:
            Dictionary with knowledge statistics
        """
        memory_stats = self.memory_service.get_memory_stats()
        vector_count = self.vector_service.get_document_count()
        
        return {
            "memory": memory_stats,
            "vector_documents": vector_count,
            "total_knowledge_items": sum(memory_stats.values()) + vector_count
        }
    
    def save_knowledge(self):
        """Manually save all knowledge to disk"""
        self.memory_service.save_memory()
        self.vector_service.save_vector_store()
        print("Knowledge saved to disk.") 