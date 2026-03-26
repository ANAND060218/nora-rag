"""
Model Manager Service
Handles lazy downloading and loading of ML models for first-run setup
Cross-platform support for Windows, Linux, and macOS
"""

import os
import sys
import json
import platform
from pathlib import Path
from typing import Dict, Optional, Callable
from dataclasses import dataclass
from enum import Enum


class ModelStatus(str, Enum):
    NOT_DOWNLOADED = "not_downloaded"
    DOWNLOADING = "downloading"
    DOWNLOADED = "downloaded"
    LOADING = "loading"
    READY = "ready"
    ERROR = "error"


@dataclass
class ModelInfo:
    name: str
    display_name: str
    size_mb: int
    status: ModelStatus = ModelStatus.NOT_DOWNLOADED
    progress: float = 0.0
    error: Optional[str] = None


class ModelManager:
    """Manages ML model downloads and loading across platforms"""
    
    # Model definitions with approximate sizes
    MODELS = {
        "sentence_transformers": ModelInfo(
            name="all-MiniLM-L6-v2",
            display_name="Text Embeddings (Sentence Transformers)",
            size_mb=90
        ),
        "clip": ModelInfo(
            name="openai/clip-vit-base-patch32",
            display_name="Image Understanding (CLIP)",
            size_mb=340
        ),
        "whisper": ModelInfo(
            name="base",
            display_name="Voice Recognition (Whisper)",
            size_mb=145
        )
    }
    
    def __init__(self):
        self._models_dir = self._get_models_directory()
        self._status_file = self._models_dir / "status.json"
        self._download_progress: Dict[str, float] = {}
        self._load_status()
    
    def _get_models_directory(self) -> Path:
        """Get the models directory - checks for bundled models first"""
        # First check for bundled models in app directory
        if getattr(sys, 'frozen', False):
            # Running as compiled exe
            app_dir = Path(sys._MEIPASS) if hasattr(sys, '_MEIPASS') else Path(sys.executable).parent
            bundled_models = app_dir / "models"
            if bundled_models.exists():
                return bundled_models
        else:
            # Development mode - check for local models folder
            local_models = Path(__file__).parent.parent / "models"
            if local_models.exists():
                return local_models
        
        # Fall back to user data directory (for downloaded models)
        system = platform.system()
        
        if system == "Windows":
            # Windows: %LOCALAPPDATA%/NORA/models
            base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
        elif system == "Darwin":
            # macOS: ~/Library/Application Support/NORA/models
            base = Path.home() / "Library" / "Application Support"
        else:
            # Linux: ~/.local/share/NORA/models
            base = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share"))
        
        models_dir = base / "NORA" / "models"
        models_dir.mkdir(parents=True, exist_ok=True)
        
        return models_dir
    
    def _load_status(self):
        """Load model status from disk"""
        if self._status_file.exists():
            try:
                with open(self._status_file, 'r') as f:
                    data = json.load(f)
                    for key, info in data.items():
                        if key in self.MODELS:
                            self.MODELS[key].status = ModelStatus(info.get("status", "not_downloaded"))
                            self.MODELS[key].progress = info.get("progress", 0.0)
            except Exception as e:
                print(f"Error loading model status: {e}")
    
    def _save_status(self):
        """Save model status to disk"""
        try:
            data = {
                key: {
                    "status": model.status.value,
                    "progress": model.progress
                }
                for key, model in self.MODELS.items()
            }
            with open(self._status_file, 'w') as f:
                json.dump(data, f)
        except Exception as e:
            print(f"Error saving model status: {e}")
    
    def get_models_dir(self) -> str:
        """Get the models directory path"""
        return str(self._models_dir)
    
    def get_status(self) -> Dict:
        """Get status of all models"""
        return {
            "models_dir": str(self._models_dir),
            "models": {
                key: {
                    "name": model.name,
                    "display_name": model.display_name,
                    "size_mb": model.size_mb,
                    "status": model.status.value,
                    "progress": model.progress,
                    "error": model.error
                }
                for key, model in self.MODELS.items()
            },
            "all_ready": all(m.status == ModelStatus.READY for m in self.MODELS.values()),
            "needs_setup": any(m.status == ModelStatus.NOT_DOWNLOADED for m in self.MODELS.values())
        }
    
    def check_models_exist(self) -> bool:
        """Check if all models are downloaded and ready"""
        # Check sentence transformers
        st_path = self._models_dir / "sentence_transformers"
        if not st_path.exists():
            return False
        
        # Check CLIP
        clip_path = self._models_dir / "clip"
        if not clip_path.exists():
            return False
        
        # Check Whisper
        whisper_path = self._models_dir / "whisper"
        if not whisper_path.exists():
            return False
        
        return True
    
    def download_sentence_transformers(self, progress_callback: Optional[Callable] = None) -> bool:
        """Download sentence transformers model"""
        model_key = "sentence_transformers"
        self.MODELS[model_key].status = ModelStatus.DOWNLOADING
        self._save_status()
        
        try:
            # Set cache directory
            cache_dir = self._models_dir / "sentence_transformers"
            cache_dir.mkdir(parents=True, exist_ok=True)
            
            # Set environment variable for transformers cache
            os.environ["TRANSFORMERS_CACHE"] = str(cache_dir)
            os.environ["SENTENCE_TRANSFORMERS_HOME"] = str(cache_dir)
            
            from sentence_transformers import SentenceTransformer
            
            if progress_callback:
                progress_callback(model_key, 10)
            
            # Download and cache model
            model = SentenceTransformer(
                self.MODELS[model_key].name,
                cache_folder=str(cache_dir)
            )
            
            if progress_callback:
                progress_callback(model_key, 100)
            
            self.MODELS[model_key].status = ModelStatus.DOWNLOADED
            self.MODELS[model_key].progress = 100.0
            self._save_status()
            
            return True
            
        except Exception as e:
            self.MODELS[model_key].status = ModelStatus.ERROR
            self.MODELS[model_key].error = str(e)
            self._save_status()
            print(f"Error downloading sentence transformers: {e}")
            return False
    
    def download_clip(self, progress_callback: Optional[Callable] = None) -> bool:
        """Download CLIP model"""
        model_key = "clip"
        self.MODELS[model_key].status = ModelStatus.DOWNLOADING
        self._save_status()
        
        try:
            cache_dir = self._models_dir / "clip"
            cache_dir.mkdir(parents=True, exist_ok=True)
            
            # Set cache directory for transformers
            os.environ["TRANSFORMERS_CACHE"] = str(cache_dir)
            
            from transformers import CLIPProcessor, CLIPModel
            
            if progress_callback:
                progress_callback(model_key, 10)
            
            # Download model
            CLIPModel.from_pretrained(
                self.MODELS[model_key].name,
                cache_dir=str(cache_dir)
            )
            
            if progress_callback:
                progress_callback(model_key, 70)
            
            # Download processor
            CLIPProcessor.from_pretrained(
                self.MODELS[model_key].name,
                cache_dir=str(cache_dir)
            )
            
            if progress_callback:
                progress_callback(model_key, 100)
            
            self.MODELS[model_key].status = ModelStatus.DOWNLOADED
            self.MODELS[model_key].progress = 100.0
            self._save_status()
            
            return True
            
        except Exception as e:
            self.MODELS[model_key].status = ModelStatus.ERROR
            self.MODELS[model_key].error = str(e)
            self._save_status()
            print(f"Error downloading CLIP: {e}")
            return False
    
    def download_whisper(self, progress_callback: Optional[Callable] = None) -> bool:
        """Download Whisper model"""
        model_key = "whisper"
        self.MODELS[model_key].status = ModelStatus.DOWNLOADING
        self._save_status()
        
        try:
            cache_dir = self._models_dir / "whisper"
            cache_dir.mkdir(parents=True, exist_ok=True)
            
            # Set environment for whisper cache
            os.environ["XDG_CACHE_HOME"] = str(self._models_dir)
            
            import whisper
            
            if progress_callback:
                progress_callback(model_key, 10)
            
            # Download model (whisper downloads to its own cache)
            whisper.load_model(
                self.MODELS[model_key].name,
                download_root=str(cache_dir)
            )
            
            if progress_callback:
                progress_callback(model_key, 100)
            
            self.MODELS[model_key].status = ModelStatus.DOWNLOADED
            self.MODELS[model_key].progress = 100.0
            self._save_status()
            
            return True
            
        except Exception as e:
            self.MODELS[model_key].status = ModelStatus.ERROR
            self.MODELS[model_key].error = str(e)
            self._save_status()
            print(f"Error downloading Whisper: {e}")
            return False
    
    def download_all(self, progress_callback: Optional[Callable] = None) -> bool:
        """Download all models sequentially"""
        success = True
        
        # Download in order
        if not self.download_sentence_transformers(progress_callback):
            success = False
        
        if not self.download_clip(progress_callback):
            success = False
        
        if not self.download_whisper(progress_callback):
            success = False
        
        return success
    
    def mark_all_ready(self):
        """Mark all models as ready after verification"""
        for key in self.MODELS:
            if self.MODELS[key].status == ModelStatus.DOWNLOADED:
                self.MODELS[key].status = ModelStatus.READY
        self._save_status()


# Global instance
model_manager = ModelManager()
