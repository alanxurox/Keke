import os
from typing import List, Dict, Any, Optional
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langchain_openai import OpenAIEmbeddings
from pydantic import BaseModel, Field


class VectorStoreConfig(BaseModel):
    """Configuration for vector store service"""
    store_directory: str = "knowledge_base/vector_store"
    index_name: str = "faiss_index"
    embedding_model: str = "text-embedding-ada-002"
    max_documents: int = 10000
    chunk_size: int = 1000
    chunk_overlap: int = 200


class VectorStoreService:
    """
    Service for handling vector storage and semantic search using FAISS and OpenAI embeddings.
    """
    
    def __init__(self, config: VectorStoreConfig = None):
        self.config = config or VectorStoreConfig()
        self.embeddings = OpenAIEmbeddings(model=self.config.embedding_model)
        self.vector_store = None
        
        # Create directory if it doesn't exist
        os.makedirs(self.config.store_directory, exist_ok=True)
        
        # Initialize vector store
        self._initialize_vector_store()
    
    def _initialize_vector_store(self) -> bool:
        """
        Initialize the vector store, loading existing one if available.
        
        Returns:
            bool: True if vector store was initialized successfully
        """
        try:
            store_path = os.path.join(self.config.store_directory, f"{self.config.index_name}.faiss")
            
            if os.path.exists(store_path):
                # Load existing vector store
                self.vector_store = FAISS.load_local(
                    folder_path=self.config.store_directory,
                    embeddings=self.embeddings,
                    index_name=self.config.index_name
                )
                print(f"Loaded existing vector store from {self.config.store_directory}")
                return True
            else:
                # Create new vector store with initial empty document
                initial_doc = Document(
                    page_content="Knowledge base initialization document",
                    metadata={"type": "system", "source": "initialization"}
                )
                
                self.vector_store = FAISS.from_documents(
                    documents=[initial_doc],
                    embedding=self.embeddings
                )
                
                # Save the new vector store
                self.save_vector_store()
                print(f"Created new vector store in {self.config.store_directory}")
                return True
                
        except Exception as e:
            print(f"Error initializing vector store: {e}")
            return False
    
    def save_vector_store(self) -> bool:
        """
        Save the vector store to disk.
        
        Returns:
            bool: True if saved successfully
        """
        if not self.vector_store:
            print("No vector store to save")
            return False
        
        try:
            self.vector_store.save_local(
                folder_path=self.config.store_directory,
                index_name=self.config.index_name
            )
            print(f"Saved vector store to {self.config.store_directory}")
            return True
        except Exception as e:
            print(f"Error saving vector store: {e}")
            return False
    
    def add_document(self, content: str, metadata: Dict[str, Any] = None) -> bool:
        """
        Add a single document to the vector store.
        
        Args:
            content: Text content of the document
            metadata: Optional metadata for the document
            
        Returns:
            bool: True if document was added successfully
        """
        return self.add_documents([content], [metadata or {}])
    
    def add_documents(self, contents: List[str], metadatas: List[Dict[str, Any]] = None) -> bool:
        """
        Add multiple documents to the vector store.
        
        Args:
            contents: List of text contents
            metadatas: Optional list of metadata dictionaries
            
        Returns:
            bool: True if documents were added successfully
        """
        if not self.vector_store:
            print("Vector store not initialized")
            return False
        
        try:
            if metadatas is None:
                metadatas = [{}] * len(contents)
            
            # Create Document objects
            documents = [
                Document(page_content=content, metadata=metadata)
                for content, metadata in zip(contents, metadatas)
            ]
            
            # Add to vector store
            self.vector_store.add_documents(documents)
            
            # Auto-save after adding documents
            self.save_vector_store()
            
            print(f"Added {len(documents)} documents to vector store")
            return True
            
        except Exception as e:
            print(f"Error adding documents: {e}")
            return False
    
    def search(self, query: str, k: int = 5, filter_metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Search for similar documents in the vector store.
        
        Args:
            query: Search query
            k: Number of results to return
            filter_metadata: Optional metadata filter
            
        Returns:
            List of search results with content and metadata
        """
        if not self.vector_store:
            print("Vector store not initialized")
            return []
        
        try:
            # Perform similarity search
            if filter_metadata:
                docs = self.vector_store.similarity_search(
                    query, 
                    k=k, 
                    filter=filter_metadata
                )
            else:
                docs = self.vector_store.similarity_search(query, k=k)
            
            # Format results
            results = []
            for doc in docs:
                results.append({
                    "content": doc.page_content,
                    "metadata": doc.metadata,
                    "score": None  # FAISS doesn't return scores by default
                })
            
            return results
            
        except Exception as e:
            print(f"Error searching vector store: {e}")
            return []
    
    def search_with_scores(self, query: str, k: int = 5, score_threshold: float = None) -> List[Dict[str, Any]]:
        """
        Search for similar documents with similarity scores.
        
        Args:
            query: Search query
            k: Number of results to return
            score_threshold: Optional minimum score threshold
            
        Returns:
            List of search results with content, metadata, and scores
        """
        if not self.vector_store:
            print("Vector store not initialized")
            return []
        
        try:
            # Perform similarity search with scores
            docs_with_scores = self.vector_store.similarity_search_with_score(query, k=k)
            
            results = []
            for doc, score in docs_with_scores:
                # Apply score threshold if specified
                if score_threshold is None or score >= score_threshold:
                    results.append({
                        "content": doc.page_content,
                        "metadata": doc.metadata,
                        "score": float(score)
                    })
            
            return results
            
        except Exception as e:
            print(f"Error searching vector store with scores: {e}")
            return []
    
    def search_by_metadata(self, metadata_filter: Dict[str, Any], k: int = 10) -> List[Dict[str, Any]]:
        """
        Search documents by metadata filters.
        
        Args:
            metadata_filter: Dictionary of metadata to filter by
            k: Maximum number of results to return
            
        Returns:
            List of matching documents
        """
        if not self.vector_store:
            print("Vector store not initialized")
            return []
        
        try:
            # Get all documents (this is a limitation of FAISS - no pure metadata filtering)
            # We'll do a broad search and then filter
            all_docs = self.vector_store.similarity_search("", k=1000)  # Get many docs
            
            # Filter by metadata
            filtered_docs = []
            for doc in all_docs:
                match = True
                for key, value in metadata_filter.items():
                    if key not in doc.metadata or doc.metadata[key] != value:
                        match = False
                        break
                
                if match:
                    filtered_docs.append({
                        "content": doc.page_content,
                        "metadata": doc.metadata,
                        "score": None
                    })
                
                # Limit results
                if len(filtered_docs) >= k:
                    break
            
            return filtered_docs
            
        except Exception as e:
            print(f"Error searching by metadata: {e}")
            return []
    
    def get_document_count(self) -> int:
        """
        Get the number of documents in the vector store.
        
        Returns:
            int: Number of documents
        """
        if not self.vector_store:
            return 0
        
        try:
            # This is an approximation as FAISS doesn't have a direct count method
            return self.vector_store.index.ntotal
        except Exception as e:
            print(f"Error getting document count: {e}")
            return 0
    
    def delete_by_metadata(self, metadata_filter: Dict[str, Any]) -> int:
        """
        Delete documents matching metadata filter.
        Note: This is a limitation with FAISS - deletion is not directly supported.
        This method will recreate the vector store without the matching documents.
        
        Args:
            metadata_filter: Metadata filter for documents to delete
            
        Returns:
            int: Number of documents deleted
        """
        if not self.vector_store:
            print("Vector store not initialized")
            return 0
        
        try:
            # Get all documents
            all_docs = self.vector_store.similarity_search("", k=10000)  # Get all docs
            
            # Filter out documents to delete
            remaining_docs = []
            deleted_count = 0
            
            for doc in all_docs:
                should_delete = True
                for key, value in metadata_filter.items():
                    if key not in doc.metadata or doc.metadata[key] != value:
                        should_delete = False
                        break
                
                if should_delete:
                    deleted_count += 1
                else:
                    remaining_docs.append(doc)
            
            # Recreate vector store with remaining documents
            if remaining_docs:
                self.vector_store = FAISS.from_documents(
                    documents=remaining_docs,
                    embedding=self.embeddings
                )
            else:
                # Create empty vector store
                empty_doc = Document(
                    page_content="Empty knowledge base",
                    metadata={"type": "system", "source": "reset"}
                )
                self.vector_store = FAISS.from_documents(
                    documents=[empty_doc],
                    embedding=self.embeddings
                )
            
            # Save updated vector store
            self.save_vector_store()
            
            print(f"Deleted {deleted_count} documents from vector store")
            return deleted_count
            
        except Exception as e:
            print(f"Error deleting documents: {e}")
            return 0
    
    def clear_all(self) -> bool:
        """
        Clear all documents from the vector store.
        
        Returns:
            bool: True if cleared successfully
        """
        try:
            # Create new empty vector store
            empty_doc = Document(
                page_content="Empty knowledge base",
                metadata={"type": "system", "source": "cleared"}
            )
            
            self.vector_store = FAISS.from_documents(
                documents=[empty_doc],
                embedding=self.embeddings
            )
            
            # Save the cleared vector store
            self.save_vector_store()
            
            print("Cleared all documents from vector store")
            return True
            
        except Exception as e:
            print(f"Error clearing vector store: {e}")
            return False 