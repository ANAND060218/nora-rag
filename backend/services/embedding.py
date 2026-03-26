"""
Embedding Service
Generates text embeddings using sentence-transformers
"""

from typing import List
from sentence_transformers import SentenceTransformer
import numpy as np


class EmbeddingService:
    """Service for generating text embeddings"""
    
    MODEL_NAME = "all-MiniLM-L6-v2"  # Lightweight model ~90MB
    
    def __init__(self):
        self._model = None
    
    def _load_model(self):
        """Load the embedding model"""
        if self._model is None:
            print(f"Loading embedding model: {self.MODEL_NAME}")
            self._model = SentenceTransformer(self.MODEL_NAME)
            print("Model loaded successfully")
    
    def is_loaded(self) -> bool:
        """Check if model is loaded"""
        return self._model is not None
    
    def embed_text(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        self._load_model()
        
        # Truncate very long texts
        if len(text) > 10000:
            text = text[:10000]
        
        embedding = self._model.encode(text, convert_to_numpy=True)
        return embedding.tolist()
    
    def embed_batch(self, texts: List[str]) -> List[List[float]]:
        """Generate embeddings for multiple texts"""
        self._load_model()
        
        # Truncate long texts
        texts = [t[:10000] if len(t) > 10000 else t for t in texts]
        
        embeddings = self._model.encode(texts, convert_to_numpy=True)
        return embeddings.tolist()
