"""
Document Ingestion Service
Handles extraction of text from various document formats
"""

import os
from pathlib import Path
from typing import List, Tuple, Optional

# Document processors
from PyPDF2 import PdfReader
from docx import Document
from PIL import Image
import pytesseract

# Configure Tesseract path for Windows
import platform
if platform.system() == "Windows":
    tesseract_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.path.exists(tesseract_path):
        pytesseract.pytesseract.tesseract_cmd = tesseract_path



class DocumentIngestionService:
    """Service for discovering and extracting content from documents"""
    
    SUPPORTED_EXTENSIONS = {
        # Documents
        '.pdf': 'pdf',
        '.docx': 'docx',
        '.doc': 'doc',
        '.txt': 'text',
        '.md': 'text',
        # Images
        '.png': 'image',
        '.jpg': 'image',
        '.jpeg': 'image',
        '.bmp': 'image',
        '.tiff': 'image',
        '.gif': 'image',
        '.webp': 'image',
        # Audio
        '.mp3': 'audio',
        '.wav': 'audio',
        '.m4a': 'audio',
        '.webm': 'audio',
        '.ogg': 'audio',
        '.flac': 'audio'
    }
    
    def __init__(self):
        pass
    
    def get_file_type(self, file_path: str) -> str:
        """Get the file type for a given file path"""
        ext = Path(file_path).suffix.lower()
        return self.SUPPORTED_EXTENSIONS.get(ext, 'unknown')
    
    def discover_files(self, folder_path: str) -> List[str]:
        """Discover all supported files in a folder recursively"""
        files = []
        folder = Path(folder_path)
        
        if not folder.exists():
            raise ValueError(f"Folder does not exist: {folder_path}")
        
        for ext in self.SUPPORTED_EXTENSIONS.keys():
            files.extend([str(f) for f in folder.rglob(f"*{ext}")])
        
        return sorted(files)
    
    def extract_content(self, file_path: str) -> Tuple[Optional[str], str]:
        """
        Extract text content from a file
        Returns: (content, file_type)
        Note: For images and audio, this returns OCR/transcription text.
              For CLIP embeddings, use multimodal service directly.
        """
        path = Path(file_path)
        ext = path.suffix.lower()
        file_type = self.SUPPORTED_EXTENSIONS.get(ext, 'unknown')
        
        try:
            if file_type == 'pdf':
                return self._extract_pdf(file_path), file_type
            elif file_type == 'docx':
                return self._extract_docx(file_path), file_type
            elif file_type == 'text':
                return self._extract_text(file_path), file_type
            elif file_type == 'image':
                return self._extract_image_ocr(file_path), file_type
            elif file_type == 'audio':
                # Audio transcription is handled separately by multimodal service
                return None, file_type
            else:
                return None, file_type
        except Exception as e:
            print(f"Error extracting {file_path}: {e}")
            return None, file_type
    
    def _extract_pdf(self, file_path: str) -> str:
        """Extract text from PDF files"""
        reader = PdfReader(file_path)
        text_parts = []
        
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)
        
        return "\n\n".join(text_parts)
    
    def _extract_docx(self, file_path: str) -> str:
        """Extract text from DOCX files"""
        doc = Document(file_path)
        text_parts = []
        
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text_parts.append(paragraph.text)
        
        # Also extract from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = [cell.text for cell in row.cells if cell.text.strip()]
                if row_text:
                    text_parts.append(" | ".join(row_text))
        
        return "\n\n".join(text_parts)
    
    def _extract_text(self, file_path: str) -> str:
        """Extract text from plain text files"""
        encodings = ['utf-8', 'latin-1', 'cp1252']
        
        for encoding in encodings:
            try:
                with open(file_path, 'r', encoding=encoding) as f:
                    return f.read()
            except UnicodeDecodeError:
                continue
        
        return ""
    
    # Track if tesseract warning was shown
    _tesseract_warned = False
    
    def _extract_image_ocr(self, file_path: str) -> str:
        """Extract text from images using OCR (requires Tesseract)"""
        try:
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return text.strip()
        except Exception as e:
            if not DocumentIngestionService._tesseract_warned and "tesseract" in str(e).lower():
                print("\n⚠️  Tesseract OCR not installed. To enable text extraction from images:")
                print("   Download from: https://github.com/UB-Mannheim/tesseract/wiki")
                print("   Images will still be indexed with CLIP for visual search.\n")
                DocumentIngestionService._tesseract_warned = True
            return ""

