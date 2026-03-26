"""
NORA - Offline RAG Backend
FastAPI server for document indexing and semantic search
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import json
import asyncio
import os
import subprocess
import platform
import tempfile
import shutil

from services.ingestion import DocumentIngestionService
from services.embedding import EmbeddingService
from services.search import SearchService
from services.file_index import FileIndexService
from services.multimodal import MultimodalService, analyze_query_intent
from services.model_manager import model_manager

app = FastAPI(
    title="NORA - Offline RAG API",
    description="Multimodal document indexing and semantic search",
    version="1.0.0"
)

# CORS for Electron app
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
ingestion_service = DocumentIngestionService()
embedding_service = EmbeddingService()
search_service = SearchService()
file_index_service = FileIndexService()
multimodal_service = MultimodalService()

# Request/Response Models
class IndexRequest(BaseModel):
    folder_path: str

class SelectiveIndexRequest(BaseModel):
    folder_path: str
    file_paths: List[str]

class SearchRequest(BaseModel):
    query: str
    top_k: int = 5
    folder_path: Optional[str] = None

class SearchResult(BaseModel):
    content: str
    source: str
    score: float
    file_type: str

class SmartSearchRequest(BaseModel):
    query: str
    top_k: int = 10
    folder_path: Optional[str] = None

class IndexStatus(BaseModel):
    status: str
    total_files: int
    processed_files: int
    current_file: Optional[str] = None
    errors: Optional[List[dict]] = None

class ChangeDetectionRequest(BaseModel):
    folder_path: str

class FileOpenRequest(BaseModel):
    file_path: str
    reveal_in_folder: bool = False

class UpdateFilesRequest(BaseModel):
    folder_path: str
    file_paths: List[str]

# Global indexing state
indexing_state = {
    "is_running": False,
    "total_files": 0,
    "processed_files": 0,
    "current_file": None,
    "errors": []
}


@app.get("/")
async def root():
    return {"message": "NORA Offline RAG API is running", "status": "healthy"}


# ===== Setup / First Run Endpoints =====

@app.get("/setup/status")
async def get_setup_status():
    """Get status of model downloads for first-run setup"""
    return model_manager.get_status()


@app.get("/setup/check")
async def check_setup_required():
    """Check if first-run setup is needed"""
    status = model_manager.get_status()
    return {
        "needs_setup": status["needs_setup"],
        "all_ready": status["all_ready"],
        "models_dir": status["models_dir"]
    }


# Global setup state
setup_state = {
    "is_running": False,
    "current_model": None,
    "progress": {},
    "error": None
}


@app.post("/setup/download")
async def start_model_download(background_tasks: BackgroundTasks):
    """Start downloading all models in background"""
    global setup_state
    
    if setup_state["is_running"]:
        return {"message": "Setup already in progress", "status": "running"}
    
    setup_state = {
        "is_running": True,
        "current_model": None,
        "progress": {
            "sentence_transformers": 0,
            "clip": 0,
            "whisper": 0
        },
        "error": None
    }
    
    print("[Backend] Setup download endpoint hit. Starting background processes...", flush=True)
    background_tasks.add_task(run_model_downloads)
    
    return {"message": "Model download started", "status": "started"}


async def run_model_downloads():
    """Background task to download all models"""
    global setup_state
    
    def progress_callback(model_key: str, progress: float):
        setup_state["current_model"] = model_key
        setup_state["progress"][model_key] = progress
        print(f"[Backend Download] Model: {model_key} | Progress: {progress}%", flush=True)
    
    try:
        print("[Backend Download] Starting download for sentence_transformers...", flush=True)
        # Download sentence transformers
        setup_state["current_model"] = "sentence_transformers"
        model_manager.download_sentence_transformers(progress_callback)
        print("[Backend Download] Completed sentence_transformers.", flush=True)
        
        print("[Backend Download] Starting download for clip...", flush=True)
        # Download CLIP
        setup_state["current_model"] = "clip"
        model_manager.download_clip(progress_callback)
        print("[Backend Download] Completed clip.", flush=True)
        
        print("[Backend Download] Starting download for whisper...", flush=True)
        # Download Whisper
        setup_state["current_model"] = "whisper"
        model_manager.download_whisper(progress_callback)
        print("[Backend Download] Completed whisper.", flush=True)
        
        print("[Backend Download] All models ready!", flush=True)
        # Mark all as ready
        model_manager.mark_all_ready()
        
    except Exception as e:
        print(f"[Backend Download] Error: {e}", flush=True)
        setup_state["error"] = str(e)
    finally:
        print("[Backend Download] Download process finished.", flush=True)
        setup_state["is_running"] = False
        setup_state["current_model"] = None


@app.get("/setup/progress")
async def get_setup_progress():
    """Get current setup/download progress"""
    return {
        "is_running": setup_state["is_running"],
        "current_model": setup_state["current_model"],
        "progress": setup_state["progress"],
        "error": setup_state["error"],
        "models": model_manager.get_status()["models"]
    }


@app.get("/setup/progress/stream")
async def setup_progress_stream():
    """Stream setup progress via SSE"""
    async def generate():
        while setup_state["is_running"]:
            data = {
                "status": "running",
                "current_model": setup_state["current_model"],
                "progress": setup_state["progress"]
            }
            yield f"data: {json.dumps(data)}\n\n"
            await asyncio.sleep(0.5)
        
        # Final update
        data = {
            "status": "complete" if not setup_state["error"] else "error",
            "progress": setup_state["progress"],
            "error": setup_state["error"]
        }
        yield f"data: {json.dumps(data)}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "services": {
        "ingestion": "ready",
        "embedding": embedding_service.is_loaded(),
        "search": "ready",
        "file_index": "ready",
        "multimodal_clip": multimodal_service.is_clip_loaded(),
        "multimodal_whisper": multimodal_service.is_whisper_loaded()
    }}


@app.post("/index")
async def index_folder(request: IndexRequest, background_tasks: BackgroundTasks):
    """Start indexing a folder in the background"""
    global indexing_state
    
    if indexing_state["is_running"]:
        raise HTTPException(status_code=400, detail="Indexing already in progress")
    
    # Reset state
    indexing_state = {
        "is_running": True,
        "total_files": 0,
        "processed_files": 0,
        "current_file": None,
        "errors": []
    }
    
    # Start background indexing
    background_tasks.add_task(run_indexing, request.folder_path)
    
    return {"message": "Indexing started", "folder": request.folder_path}


async def run_indexing(folder_path: str):
    """Background task to index documents with multimodal support"""
    global indexing_state
    
    try:
        # Discover files
        files = ingestion_service.discover_files(folder_path)
        indexing_state["total_files"] = len(files)
        
        for i, file_path in enumerate(files):
            indexing_state["current_file"] = file_path
            indexing_state["processed_files"] = i
            
            try:
                file_type = ingestion_service.get_file_type(file_path)
                
                if file_type == 'image':
                    # Use CLIP for image embeddings (visual semantic search)
                    embedding = multimodal_service.embed_image(file_path)
                    if embedding:
                        # Store ONLY in CLIP collection (512-dim embeddings)
                        # Main collection uses 384-dim sentence-transformers embeddings
                        search_service.add_clip_embedding(
                            embedding=embedding,
                            source=file_path,
                            file_type=file_type,
                            folder_path=folder_path,
                            description=os.path.basename(file_path)
                        )
                        file_index_service.add_file(
                            file_path=file_path,
                            folder_path=folder_path,
                            file_type=file_type,
                            chunk_count=1
                        )
                
                elif file_type == 'audio':
                    # Transcribe audio with Whisper then embed text
                    transcription = multimodal_service.transcribe_audio(file_path)
                    if transcription:
                        embedding = embedding_service.embed_text(transcription)
                        search_service.add_document(
                            content=transcription,
                            embedding=embedding,
                            source=file_path,
                            file_type=file_type,
                            folder_path=folder_path,
                            chunk_index=0
                        )
                        file_index_service.add_file(
                            file_path=file_path,
                            folder_path=folder_path,
                            file_type=file_type,
                            chunk_count=1
                        )
                
                else:
                    # Text-based documents (PDF, DOCX, TXT)
                    content, _ = ingestion_service.extract_content(file_path)
                    if content:
                        embedding = embedding_service.embed_text(content)
                        search_service.add_document(
                            content=content,
                            embedding=embedding,
                            source=file_path,
                            file_type=file_type,
                            folder_path=folder_path,
                            chunk_index=0
                        )
                        file_index_service.add_file(
                            file_path=file_path,
                            folder_path=folder_path,
                            file_type=file_type,
                            chunk_count=1
                        )
                        
            except Exception as e:
                indexing_state["errors"].append({"file": file_path, "error": str(e)})
        
        indexing_state["processed_files"] = len(files)
        
    finally:
        indexing_state["is_running"] = False
        indexing_state["current_file"] = None


@app.post("/index/selective")
async def index_selective(request: SelectiveIndexRequest, background_tasks: BackgroundTasks):
    """Index specific files only"""
    global indexing_state
    
    if indexing_state["is_running"]:
        raise HTTPException(status_code=400, detail="Indexing already in progress")
    
    # Reset state
    indexing_state = {
        "is_running": True,
        "total_files": len(request.file_paths),
        "processed_files": 0,
        "current_file": None,
        "errors": []
    }
    
    # Start background indexing
    background_tasks.add_task(run_selective_indexing, request.folder_path, request.file_paths)
    
    return {"message": "Selective indexing started", "file_count": len(request.file_paths)}


async def run_selective_indexing(folder_path: str, file_paths: List[str]):
    """Background task to index specific files"""
    global indexing_state
    
    try:
        for i, file_path in enumerate(file_paths):
            indexing_state["current_file"] = file_path
            indexing_state["processed_files"] = i
            
            try:
                # Extract content
                content, file_type = ingestion_service.extract_content(file_path)
                
                if content:
                    # Generate embedding and store
                    embedding = embedding_service.embed_text(content)
                    search_service.add_document(
                        content=content,
                        embedding=embedding,
                        source=file_path,
                        file_type=file_type,
                        folder_path=folder_path,
                        chunk_index=0
                    )
                    
                    # Track in file index
                    file_index_service.add_file(
                        file_path=file_path,
                        folder_path=folder_path,
                        file_type=file_type,
                        chunk_count=1
                    )
            except Exception as e:
                indexing_state["errors"].append({"file": file_path, "error": str(e)})
        
        indexing_state["processed_files"] = len(file_paths)
        
    finally:
        indexing_state["is_running"] = False
        indexing_state["current_file"] = None


@app.get("/index/status")
async def get_index_status():
    """Get current indexing status"""
    return IndexStatus(
        status="running" if indexing_state["is_running"] else "idle",
        total_files=indexing_state["total_files"],
        processed_files=indexing_state["processed_files"],
        current_file=indexing_state["current_file"],
        errors=indexing_state["errors"] if not indexing_state["is_running"] else None
    )


@app.get("/index/progress")
async def index_progress_stream():
    """Stream indexing progress via SSE"""
    async def generate():
        while indexing_state["is_running"]:
            data = {
                "status": "running",
                "total": indexing_state["total_files"],
                "processed": indexing_state["processed_files"],
                "current": indexing_state["current_file"]
            }
            yield f"data: {json.dumps(data)}\n\n"
            await asyncio.sleep(0.5)
        
        # Final update
        data = {
            "status": "complete",
            "total": indexing_state["total_files"],
            "processed": indexing_state["processed_files"],
            "errors": indexing_state["errors"]
        }
        yield f"data: {json.dumps(data)}\n\n"
    
    return StreamingResponse(generate(), media_type="text/event-stream")


@app.post("/search", response_model=List[SearchResult])
async def search_documents(request: SearchRequest):
    """Search indexed documents"""
    # Embed query
    query_embedding = embedding_service.embed_text(request.query)
    
    # Search
    results = search_service.search(query_embedding, top_k=request.top_k * 2 if request.folder_path else request.top_k)
    
    # Filter by folder if specified
    if request.folder_path:
        results = [
            r for r in results
            if r["source"].startswith(request.folder_path)
        ][:request.top_k]
    
    return [
        SearchResult(
            content=r["content"][:500],  # Truncate for preview
            source=r["source"],
            score=r["score"],
            file_type=r["file_type"]
        )
        for r in results
    ]


@app.post("/search/smart")
async def smart_search(request: SmartSearchRequest):
    """
    Smart search with automatic file type detection from query.
    Analyzes the query to determine if user wants images, audio, documents, or specific file types.
    """
    # Analyze query to extract intent and file type filter
    cleaned_query, file_type_filter = analyze_query_intent(request.query)
    
    # Specific file extensions that should filter by source path
    specific_extensions = ['pdf', 'docx', 'pptx', 'xlsx', 'txt', 'md']
    
    # Determine which embedding and collection to use based on filter
    if file_type_filter == 'image':
        # Use CLIP text embedding for image search in CLIP collection
        query_embedding = multimodal_service.embed_text_clip(cleaned_query)
        if query_embedding:
            # Search CLIP collection for images
            results = search_service.search_clip(query_embedding, top_k=request.top_k)
            filtered_results = results
        else:
            # Fallback if CLIP not available
            filtered_results = []
    else:
        # Use text embedding for documents/audio in main collection
        query_embedding = embedding_service.embed_text(cleaned_query)
        
        # Search with more results to filter
        results = search_service.search(query_embedding, top_k=request.top_k * 3)
        
        # Filter by file type or file extension
        if file_type_filter:
            if file_type_filter in specific_extensions:
                # Filter by file extension in source path
                filtered_results = [
                    r for r in results 
                    if r["source"].lower().endswith(f'.{file_type_filter}')
                ]
            elif file_type_filter == 'document':
                # General document filter - include common doc types
                doc_extensions = ['.pdf', '.docx', '.doc', '.txt', '.md', '.pptx', '.ppt', '.xlsx', '.xls']
                filtered_results = [
                    r for r in results 
                    if any(r["source"].lower().endswith(ext) for ext in doc_extensions)
                ]
            else:
                # Filter by file_type metadata (audio, etc.)
                filtered_results = [
                    r for r in results 
                    if r["file_type"] == file_type_filter
                ]
        else:
            filtered_results = results
        
        # Filter by folder if specified
        if request.folder_path:
            filtered_results = [
                r for r in filtered_results
                if r["source"].startswith(request.folder_path)
            ]
        
        # Trim to requested count
        filtered_results = filtered_results[:request.top_k]
    
    # Also apply folder filter to image results
    if file_type_filter == 'image' and request.folder_path:
        filtered_results = [
            r for r in filtered_results
            if r["source"].startswith(request.folder_path)
        ][:request.top_k]
    
    return {
        "query": request.query,
        "cleaned_query": cleaned_query,
        "detected_filter": file_type_filter,
        "results": [
            {
                "content": r["content"][:500],
                "source": r["source"],
                "score": r["score"],
                "file_type": r["file_type"]
            }
            for r in filtered_results
        ]
    }


@app.post("/search/voice")
async def voice_search(audio: UploadFile = File(...), top_k: int = 5):
    """
    Search using voice input.
    Transcribe audio with Whisper, then search with the transcription.
    """
    # Save uploaded file temporarily
    temp_dir = tempfile.mkdtemp()
    temp_path = os.path.join(temp_dir, f"audio_{audio.filename}")
    
    try:
        with open(temp_path, "wb") as f:
            content = await audio.read()
            f.write(content)
        
        # Transcribe with Whisper
        transcription = multimodal_service.transcribe_audio(temp_path)
        
        if not transcription:
            return {
                "transcription": "",
                "error": "Could not transcribe audio",
                "results": []
            }
        
        # Search with transcription
        query_embedding = embedding_service.embed_text(transcription)
        results = search_service.search(query_embedding, top_k=top_k)
        
        return {
            "transcription": transcription,
            "results": [
                {
                    "content": r["content"][:500],
                    "source": r["source"],
                    "score": r["score"],
                    "file_type": r["file_type"]
                }
                for r in results
            ]
        }
    
    finally:
        # Cleanup temp files
        shutil.rmtree(temp_dir, ignore_errors=True)


@app.post("/search/image")
async def image_search(image: UploadFile = File(...), top_k: int = 5):
    """
    Search using an image.
    Use CLIP to find visually similar images in the index.
    """
    # Save uploaded file temporarily
    temp_dir = tempfile.mkdtemp()
    temp_path = os.path.join(temp_dir, f"image_{image.filename}")
    
    try:
        with open(temp_path, "wb") as f:
            content = await image.read()
            f.write(content)
        
        # Get CLIP embedding for the uploaded image
        query_embedding = multimodal_service.embed_image(temp_path)
        
        if not query_embedding:
            return {
                "error": "Could not process image",
                "results": []
            }
        
        # Search CLIP collection for similar images
        results = search_service.search_clip(query_embedding, top_k=top_k)
        
        return {
            "results": [
                {
                    "content": r["content"][:500],
                    "source": r["source"],
                    "score": r["score"],
                    "file_type": r["file_type"]
                }
                for r in results
            ]
        }
    
    finally:
        # Cleanup temp files
        shutil.rmtree(temp_dir, ignore_errors=True)


# ===== File Management Endpoints =====

@app.get("/files/tree")
async def get_file_tree():
    """Get indexed files as a tree structure"""
    return file_index_service.get_folder_tree()


@app.get("/files/stats")
async def get_file_stats():
    """Get file index statistics"""
    return file_index_service.get_stats()


@app.get("/files/detailed-stats")
async def get_detailed_file_stats():
    """Get detailed file statistics with type breakdown and sizes"""
    return file_index_service.get_detailed_stats()


@app.get("/files/list")
async def get_all_files():
    """Get list of all indexed files with their details"""
    return {"files": file_index_service.get_all_files()}


@app.delete("/files/delete")
async def delete_single_file(file_path: str):
    """Delete a single file from the index"""
    try:
        # Delete from search collections
        deleted_count = search_service.delete_by_source(file_path)
        # Delete from file index
        file_index_service.delete_file(file_path)
        return {"message": "File deleted", "path": file_path, "deleted_embeddings": deleted_count}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/files/folders")
async def get_indexed_folders():
    """Get list of indexed folders"""
    return {"folders": file_index_service.get_indexed_folders()}


@app.post("/files/changes")
async def detect_changes(request: ChangeDetectionRequest):
    """Detect changes in an indexed folder"""
    folder_path = request.folder_path
    
    try:
        # Discover current files
        current_files = ingestion_service.discover_files(folder_path)
        
        # Compare with indexed files
        changes = file_index_service.detect_changes(folder_path, current_files)
        
        return {
            "folder_path": folder_path,
            "added": changes.added,
            "deleted": changes.deleted,
            "modified": changes.modified,
            "unchanged": len(changes.unchanged),
            "has_changes": bool(changes.added or changes.deleted or changes.modified)
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/files/update")
async def update_files(request: UpdateFilesRequest, background_tasks: BackgroundTasks):
    """Update (re-index) specific files"""
    global indexing_state
    
    if indexing_state["is_running"]:
        raise HTTPException(status_code=400, detail="Indexing already in progress")
    
    # Delete old embeddings for these files first
    for file_path in request.file_paths:
        search_service.delete_by_source(file_path)
        file_index_service.delete_file(file_path)
    
    # Reset state
    indexing_state = {
        "is_running": True,
        "total_files": len(request.file_paths),
        "processed_files": 0,
        "current_file": None,
        "errors": []
    }
    
    # Re-index the files
    background_tasks.add_task(run_selective_indexing, request.folder_path, request.file_paths)
    
    return {"message": "Update started", "file_count": len(request.file_paths)}


@app.post("/files/open")
async def open_file(request: FileOpenRequest):
    """Open a file or reveal it in folder"""
    file_path = request.file_path
    
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found")
    
    try:
        system = platform.system()
        
        if request.reveal_in_folder:
            # Reveal in file explorer
            if system == "Windows":
                subprocess.run(["explorer", "/select,", file_path])
            elif system == "Darwin":  # macOS
                subprocess.run(["open", "-R", file_path])
            else:  # Linux
                subprocess.run(["xdg-open", os.path.dirname(file_path)])
        else:
            # Open with default application
            if system == "Windows":
                os.startfile(file_path)
            elif system == "Darwin":
                subprocess.run(["open", file_path])
            else:
                subprocess.run(["xdg-open", file_path])
        
        return {"message": "File opened", "path": file_path}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_stats():
    """Get database statistics"""
    search_stats = search_service.get_stats()
    file_stats = file_index_service.get_stats()
    return {
        **search_stats,
        "file_index": file_stats
    }


@app.delete("/clear")
async def clear_database():
    """Clear all indexed documents"""
    search_service.clear()
    file_index_service.clear()
    return {"message": "Database cleared"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

