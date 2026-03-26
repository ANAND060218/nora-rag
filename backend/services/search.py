"""
Search Service
Semantic search using ChromaDB vector database
"""

import chromadb
from chromadb.config import Settings
from typing import List, Dict, Any, Optional
import os
from pathlib import Path


class SearchService:
    """Service for storing and searching document embeddings"""
    
    COLLECTION_NAME = "nora_documents"
    CLIP_COLLECTION_NAME = "nora_clip_embeddings"
    
    def __init__(self, persist_dir: str = None):
        if persist_dir is None:
            # Default to user data directory
            persist_dir = os.path.join(os.path.expanduser("~"), ".nora", "chromadb")
        
        Path(persist_dir).mkdir(parents=True, exist_ok=True)
        
        self._client = chromadb.PersistentClient(path=persist_dir)
        
        # Text embeddings collection (sentence-transformers)
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        
        # CLIP embeddings collection (for images)
        self._clip_collection = self._client.get_or_create_collection(
            name=self.CLIP_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        
        self._doc_counter = self._collection.count()
        self._clip_counter = self._clip_collection.count()
    
    def add_document(
        self,
        content: str,
        embedding: List[float],
        source: str,
        file_type: str,
        folder_path: Optional[str] = None,
        chunk_index: int = 0
    ) -> str:
        """Add a document to the vector store"""
        doc_id = f"doc_{self._doc_counter}"
        
        metadata = {
            "source": source,
            "file_type": file_type,
            "filename": os.path.basename(source),
            "chunk_index": chunk_index
        }
        
        if folder_path:
            metadata["folder_path"] = folder_path
        
        self._collection.add(
            ids=[doc_id],
            embeddings=[embedding],
            documents=[content],
            metadatas=[metadata]
        )
        
        self._doc_counter += 1
        return doc_id
    
    def add_clip_embedding(
        self,
        embedding: List[float],
        source: str,
        file_type: str,
        folder_path: Optional[str] = None,
        description: str = ""
    ) -> str:
        """Add a CLIP embedding for an image"""
        clip_id = f"clip_{self._clip_counter}"
        
        metadata = {
            "source": source,
            "file_type": file_type,
            "filename": os.path.basename(source)
        }
        
        if folder_path:
            metadata["folder_path"] = folder_path
        
        self._clip_collection.add(
            ids=[clip_id],
            embeddings=[embedding],
            documents=[description or os.path.basename(source)],
            metadatas=[metadata]
        )
        
        self._clip_counter += 1
        return clip_id
    
    def search(
        self,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for similar documents"""
        if self._collection.count() == 0:
            return []
        
        results = self._collection.query(
            query_embeddings=[query_embedding],
            n_results=min(top_k, self._collection.count())
        )
        
        # Format results
        formatted = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                formatted.append({
                    "content": doc,
                    "source": metadata.get('source', ''),
                    "file_type": metadata.get('file_type', ''),
                    "filename": metadata.get('filename', ''),
                    "chunk_index": metadata.get('chunk_index', 0),
                    "score": 1 - results['distances'][0][i]  # Convert distance to similarity
                })
        
        return formatted
    
    def search_with_filter(
        self,
        query_embedding: List[float],
        file_type: Optional[str] = None,
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search with optional file type filter"""
        if self._collection.count() == 0:
            return []
        
        where_filter = None
        if file_type:
            where_filter = {"file_type": file_type}
        
        results = self._collection.query(
            query_embeddings=[query_embedding],
            where=where_filter,
            n_results=min(top_k, self._collection.count())
        )
        
        # Format results
        formatted = []
        if results['documents'] and results['documents'][0]:
            for i, doc in enumerate(results['documents'][0]):
                metadata = results['metadatas'][0][i]
                formatted.append({
                    "content": doc,
                    "source": metadata.get('source', ''),
                    "file_type": metadata.get('file_type', ''),
                    "filename": metadata.get('filename', ''),
                    "chunk_index": metadata.get('chunk_index', 0),
                    "score": 1 - results['distances'][0][i]
                })
        
        return formatted
    
    def search_clip(
        self,
        query_embedding: List[float],
        top_k: int = 5
    ) -> List[Dict[str, Any]]:
        """Search for similar images using CLIP embeddings"""
        try:
            if self._clip_collection.count() == 0:
                return []
            
            results = self._clip_collection.query(
                query_embeddings=[query_embedding],
                n_results=min(top_k, self._clip_collection.count())
            )
            
            # Format results
            formatted = []
            if results['documents'] and results['documents'][0]:
                for i, doc in enumerate(results['documents'][0]):
                    metadata = results['metadatas'][0][i]
                    formatted.append({
                        "content": doc,
                        "source": metadata.get('source', ''),
                        "file_type": metadata.get('file_type', ''),
                        "filename": metadata.get('filename', ''),
                        "score": 1 - results['distances'][0][i]
                    })
            
            return formatted
        except Exception as e:
            # Handle cases where CLIP collection is empty or uninitialized
            print(f"CLIP search error (likely empty collection): {e}")
            return []
    
    def get_all_sources(self) -> List[str]:
        """Get all unique source file paths"""
        if self._collection.count() == 0:
            return []
        
        # Get all documents with metadata
        results = self._collection.get(include=["metadatas"])
        
        sources = set()
        if results['metadatas']:
            for meta in results['metadatas']:
                if 'source' in meta:
                    sources.add(meta['source'])
        
        return list(sources)
    
    def delete_by_source(self, source: str) -> int:
        """Delete all documents from a specific source file"""
        deleted_count = 0
        
        # Delete from text collection
        if self._collection.count() > 0:
            results = self._collection.get(
                where={"source": source},
                include=["metadatas"]
            )
            if results['ids']:
                self._collection.delete(ids=results['ids'])
                deleted_count += len(results['ids'])
        
        # Delete from CLIP collection
        if self._clip_collection.count() > 0:
            results = self._clip_collection.get(
                where={"source": source},
                include=["metadatas"]
            )
            if results['ids']:
                self._clip_collection.delete(ids=results['ids'])
                deleted_count += len(results['ids'])
        
        return deleted_count
    
    def get_stats(self) -> Dict[str, Any]:
        """Get collection statistics"""
        count = self._collection.count()
        clip_count = self._clip_collection.count()
        sources = self.get_all_sources()
        return {
            "total_documents": count,
            "total_clip_embeddings": clip_count,
            "total_files": len(sources),
            "collection_name": self.COLLECTION_NAME
        }
    
    def clear(self):
        """Clear all documents"""
        # Clear text collection
        self._client.delete_collection(self.COLLECTION_NAME)
        self._collection = self._client.get_or_create_collection(
            name=self.COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        self._doc_counter = 0
        
        # Clear CLIP collection
        self._client.delete_collection(self.CLIP_COLLECTION_NAME)
        self._clip_collection = self._client.get_or_create_collection(
            name=self.CLIP_COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"}
        )
        self._clip_counter = 0

