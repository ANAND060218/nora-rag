"""
Multimodal Embedding Service
CLIP for image embeddings, Whisper for audio transcription
"""

import os
from typing import List, Optional, Tuple
from PIL import Image
import torch

# Lazy loading for models
_clip_model = None
_clip_processor = None
_whisper_model = None


class MultimodalService:
    """Service for multimodal embeddings and transcription"""
    
    # CLIP model - ~340MB download
    CLIP_MODEL = "openai/clip-vit-base-patch32"
    # Whisper model - ~145MB download  
    WHISPER_MODEL = "base"
    
    def __init__(self):
        self._clip_loaded = False
        self._whisper_loaded = False
    
    def _load_clip(self):
        """Load CLIP model for image/text embeddings"""
        global _clip_model, _clip_processor
        
        if _clip_model is None:
            print(f"Loading CLIP model: {self.CLIP_MODEL}")
            from transformers import CLIPProcessor, CLIPModel
            
            _clip_model = CLIPModel.from_pretrained(self.CLIP_MODEL)
            _clip_processor = CLIPProcessor.from_pretrained(self.CLIP_MODEL)
            
            # Use GPU if available
            if torch.cuda.is_available():
                _clip_model = _clip_model.cuda()
            
            print("CLIP model loaded successfully")
        
        self._clip_loaded = True
    
    def _load_whisper(self):
        """Load Whisper model for audio transcription"""
        global _whisper_model
        
        if _whisper_model is None:
            print(f"Loading Whisper model: {self.WHISPER_MODEL}")
            import whisper
            
            _whisper_model = whisper.load_model(self.WHISPER_MODEL)
            print("Whisper model loaded successfully")
        
        self._whisper_loaded = True
    
    def embed_image(self, image_path: str) -> List[float]:
        """Generate CLIP embedding for an image"""
        self._load_clip()
        
        try:
            image = Image.open(image_path).convert("RGB")
            
            inputs = _clip_processor(images=image, return_tensors="pt")
            
            if torch.cuda.is_available():
                inputs = {k: v.cuda() for k, v in inputs.items()}
            
            with torch.no_grad():
                image_features = _clip_model.get_image_features(**inputs)
            
            # Normalize
            image_features = image_features / image_features.norm(dim=-1, keepdim=True)
            
            return image_features.cpu().numpy().flatten().tolist()
        
        except Exception as e:
            print(f"Error embedding image {image_path}: {e}")
            return []
    
    def embed_text_clip(self, text: str) -> List[float]:
        """Generate CLIP embedding for text (for cross-modal search)"""
        self._load_clip()
        
        try:
            inputs = _clip_processor(text=[text], return_tensors="pt", padding=True, truncation=True)
            
            if torch.cuda.is_available():
                inputs = {k: v.cuda() for k, v in inputs.items()}
            
            with torch.no_grad():
                text_features = _clip_model.get_text_features(**inputs)
            
            # Normalize
            text_features = text_features / text_features.norm(dim=-1, keepdim=True)
            
            return text_features.cpu().numpy().flatten().tolist()
        
        except Exception as e:
            print(f"Error embedding text with CLIP: {e}")
            return []
    
    def transcribe_audio(self, audio_path: str) -> str:
        """Transcribe audio file to text using Whisper"""
        self._load_whisper()
        
        try:
            result = _whisper_model.transcribe(audio_path)
            return result["text"].strip()
        
        except Exception as e:
            print(f"Error transcribing audio {audio_path}: {e}")
            return ""
    
    def is_clip_loaded(self) -> bool:
        return self._clip_loaded
    
    def is_whisper_loaded(self) -> bool:
        return self._whisper_loaded


def analyze_query_intent(query: str) -> Tuple[str, Optional[str]]:
    """
    Analyze search query to determine user intent and file type filter
    
    Returns:
        Tuple of (cleaned_query, file_type_filter)
        file_type_filter can be: 'image', 'audio', 'document', 'pdf', 'docx', 'pptx', 'xlsx', 'txt', or None (all types)
    """
    query_lower = query.lower()
    
    # Specific file type keywords (check first for exact file type requests)
    specific_file_types = {
        # PDF
        'pdf': 'pdf',
        'pdf file': 'pdf',
        'pdf files': 'pdf',
        'pdf document': 'pdf',
        
        # Word/DOCX
        'docx': 'docx',
        'doc file': 'docx',
        'doc files': 'docx',
        'word': 'docx',
        'word file': 'docx',
        'word files': 'docx',
        'word document': 'docx',
        'word documents': 'docx',
        
        # PowerPoint/PPTX
        'pptx': 'pptx',
        'ppt': 'pptx',
        'ppt file': 'pptx',
        'ppt files': 'pptx',
        'powerpoint': 'pptx',
        'presentation': 'pptx',
        'presentations': 'pptx',
        'slides': 'pptx',
        
        # Excel/XLSX
        'xlsx': 'xlsx',
        'xls': 'xlsx',
        'excel': 'xlsx',
        'excel file': 'xlsx',
        'excel files': 'xlsx',
        'spreadsheet': 'xlsx',
        'spreadsheets': 'xlsx',
        
        # Text files
        'txt': 'txt',
        'txt file': 'txt',
        'txt files': 'txt',
        'text file': 'txt',
        'text files': 'txt',
        'markdown': 'md',
        'md file': 'md',
    }
    
    # Image keywords
    image_keywords = [
        'image', 'images', 'photo', 'photos', 'picture', 'pictures',
        'img', 'jpg', 'png', 'screenshot', 'graphic', 'visual',
        'show me a', 'find image', 'find photo'
    ]
    
    # Audio keywords  
    audio_keywords = [
        'audio', 'sound', 'voice', 'recording', 'mp3', 'wav',
        'podcast', 'music', 'song', 'speech', 'spoken',
        'audio file', 'audio about', 'recording of', 'audio that'
    ]
    
    # General document keywords (fallback)
    document_keywords = [
        'document', 'documents', 'report', 'reports',
        'paper', 'article', 'notes', 'written', 'file', 'files'
    ]
    
    file_type = None
    cleaned_query = query
    
    # First check for specific file type requests (sorted by length desc for best match)
    sorted_types = sorted(specific_file_types.keys(), key=len, reverse=True)
    for keyword in sorted_types:
        if keyword in query_lower:
            file_type = specific_file_types[keyword]
            # Clean the query
            cleaned_query = query_lower.replace(keyword, '').strip()
            break
    
    # Check for image intent
    if file_type is None:
        for keyword in image_keywords:
            if keyword in query_lower:
                file_type = 'image'
                cleaned_query = query_lower.replace(keyword, '').strip()
                break
    
    # Check for audio intent
    if file_type is None:
        for keyword in audio_keywords:
            if keyword in query_lower:
                file_type = 'audio'
                cleaned_query = query_lower.replace(keyword, '').strip()
                break
    
    # Check for general document intent (only if nothing else matched)
    if file_type is None:
        for keyword in document_keywords:
            if keyword in query_lower:
                file_type = 'document'
                cleaned_query = query_lower.replace(keyword, '').strip()
                break
    
    # Clean up common phrases
    cleanup_phrases = ['show me', 'find me', 'get me', 'give me', 'about', 'of', 'that contains', 'with', 'all', 'my', 'the']
    for phrase in cleanup_phrases:
        cleaned_query = cleaned_query.replace(phrase, ' ')
    
    # Clean whitespace
    cleaned_query = ' '.join(cleaned_query.split()).strip()
    
    # If query is empty after cleaning, use original
    if not cleaned_query:
        cleaned_query = query
    
    return cleaned_query, file_type
