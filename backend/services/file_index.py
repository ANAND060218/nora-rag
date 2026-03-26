"""
File Index Service
Tracks indexed files with metadata for change detection and file tree visualization
"""

import os
import sqlite3
import hashlib
from pathlib import Path
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass


@dataclass
class FileInfo:
    """Information about an indexed file"""
    id: int
    file_path: str
    folder_path: str
    file_hash: str
    file_type: str
    file_size: int
    last_modified: float
    indexed_at: str
    chunk_count: int


@dataclass
class ChangeReport:
    """Report of changes detected in indexed folder"""
    added: List[str]
    deleted: List[str]
    modified: List[str]
    unchanged: List[str]


class FileIndexService:
    """Service for tracking indexed files with metadata"""
    
    def __init__(self, db_path: str = None):
        if db_path is None:
            db_path = os.path.join(os.path.expanduser("~"), ".nora", "file_index.db")
        
        Path(os.path.dirname(db_path)).mkdir(parents=True, exist_ok=True)
        self.db_path = db_path
        self._init_db()
    
    def _init_db(self):
        """Initialize the SQLite database"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS indexed_files (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    file_path TEXT UNIQUE NOT NULL,
                    folder_path TEXT NOT NULL,
                    file_hash TEXT NOT NULL,
                    file_type TEXT NOT NULL,
                    file_size INTEGER NOT NULL,
                    last_modified REAL NOT NULL,
                    indexed_at TEXT NOT NULL,
                    chunk_count INTEGER DEFAULT 1
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_folder_path 
                ON indexed_files(folder_path)
            """)
            conn.commit()
    
    def _compute_file_hash(self, file_path: str) -> str:
        """Compute MD5 hash of file for change detection"""
        hasher = hashlib.md5()
        try:
            with open(file_path, 'rb') as f:
                # Read in chunks for large files
                for chunk in iter(lambda: f.read(65536), b''):
                    hasher.update(chunk)
            return hasher.hexdigest()
        except Exception:
            return ""
    
    def add_file(
        self,
        file_path: str,
        folder_path: str,
        file_type: str,
        chunk_count: int = 1
    ) -> int:
        """Add or update a file in the index"""
        path = Path(file_path)
        file_hash = self._compute_file_hash(file_path)
        file_size = path.stat().st_size
        last_modified = path.stat().st_mtime
        indexed_at = datetime.now().isoformat()
        
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                INSERT OR REPLACE INTO indexed_files 
                (file_path, folder_path, file_hash, file_type, file_size, 
                 last_modified, indexed_at, chunk_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (file_path, folder_path, file_hash, file_type, file_size,
                  last_modified, indexed_at, chunk_count))
            conn.commit()
            return conn.execute(
                "SELECT id FROM indexed_files WHERE file_path = ?", 
                (file_path,)
            ).fetchone()[0]
    
    def get_file(self, file_path: str) -> Optional[FileInfo]:
        """Get info for a specific file"""
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute(
                "SELECT * FROM indexed_files WHERE file_path = ?",
                (file_path,)
            ).fetchone()
            if row:
                return FileInfo(*row)
            return None
    
    def get_all_files(self) -> List[Dict[str, Any]]:
        """Get all indexed files as JSON-serializable dicts"""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute("SELECT * FROM indexed_files ORDER BY file_path").fetchall()
            files = []
            for row in rows:
                f = FileInfo(*row)
                files.append({
                    "id": f.id,
                    "file_path": f.file_path,
                    "folder_path": f.folder_path,
                    "file_name": os.path.basename(f.file_path),
                    "file_type": f.file_type,
                    "file_size": f.file_size,
                    "indexed_at": f.indexed_at
                })
            return files
    
    def get_files_by_folder(self, folder_path: str) -> List[FileInfo]:
        """Get all files indexed from a specific folder"""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT * FROM indexed_files WHERE folder_path = ?",
                (folder_path,)
            ).fetchall()
            return [FileInfo(*row) for row in rows]
    
    def get_indexed_folders(self) -> List[str]:
        """Get list of unique indexed folders"""
        with sqlite3.connect(self.db_path) as conn:
            rows = conn.execute(
                "SELECT DISTINCT folder_path FROM indexed_files"
            ).fetchall()
            return [row[0] for row in rows]
    
    def delete_file(self, file_path: str):
        """Remove a file from the index"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "DELETE FROM indexed_files WHERE file_path = ?",
                (file_path,)
            )
            conn.commit()
    
    def delete_folder(self, folder_path: str):
        """Remove all files from a folder from the index"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                "DELETE FROM indexed_files WHERE folder_path = ?",
                (folder_path,)
            )
            conn.commit()
    
    def clear(self):
        """Clear all indexed files"""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("DELETE FROM indexed_files")
            conn.commit()
    
    def detect_changes(self, folder_path: str, discovered_files: List[str]) -> ChangeReport:
        """
        Detect changes between indexed files and current filesystem state
        
        Args:
            folder_path: The folder being checked
            discovered_files: List of file paths currently in the folder
        
        Returns:
            ChangeReport with added, deleted, modified, and unchanged files
        """
        indexed_files = self.get_files_by_folder(folder_path)
        indexed_paths = {f.file_path: f for f in indexed_files}
        discovered_set = set(discovered_files)
        
        added = []
        deleted = []
        modified = []
        unchanged = []
        
        # Check for added and modified files
        for file_path in discovered_files:
            if file_path not in indexed_paths:
                added.append(file_path)
            else:
                # Check if file has been modified
                indexed_file = indexed_paths[file_path]
                try:
                    current_mtime = Path(file_path).stat().st_mtime
                    if current_mtime > indexed_file.last_modified:
                        # File modified, verify with hash
                        current_hash = self._compute_file_hash(file_path)
                        if current_hash != indexed_file.file_hash:
                            modified.append(file_path)
                        else:
                            unchanged.append(file_path)
                    else:
                        unchanged.append(file_path)
                except Exception:
                    modified.append(file_path)
        
        # Check for deleted files
        for indexed_path in indexed_paths:
            if indexed_path not in discovered_set:
                deleted.append(indexed_path)
        
        return ChangeReport(
            added=added,
            deleted=deleted,
            modified=modified,
            unchanged=unchanged
        )
    
    def get_folder_tree(self) -> Dict[str, Any]:
        """
        Get indexed files as a hierarchical tree structure
        
        Returns:
            Dict with tree structure for UI rendering
        """
        files = self.get_all_files()
        
        if not files:
            return {"folders": [], "total_files": 0}
        
        # Group by folder (files are now dicts with 'folder_path' key)
        folders_dict: Dict[str, List[Dict]] = {}
        for f in files:
            folder = f['folder_path']
            if folder not in folders_dict:
                folders_dict[folder] = []
            folders_dict[folder].append(f)
        
        # Build tree structure
        folders = []
        for folder_path, folder_files in folders_dict.items():
            # Build hierarchical structure within folder
            tree = self._build_tree(folder_path, folder_files)
            folders.append({
                "path": folder_path,
                "name": os.path.basename(folder_path),
                "children": tree,
                "file_count": len(folder_files)
            })
        
        return {
            "folders": folders,
            "total_files": len(files)
        }
    
    def _build_tree(self, base_path: str, files: List[Dict]) -> List[Dict]:
        """Build hierarchical tree from flat file list (files are dicts)"""
        tree: Dict[str, Any] = {}
        
        for f in files:
            # Get relative path from base folder
            rel_path = os.path.relpath(f['file_path'], base_path)
            parts = Path(rel_path).parts
            
            current = tree
            for i, part in enumerate(parts):
                if i == len(parts) - 1:
                    # It's a file
                    if "_files" not in current:
                        current["_files"] = []
                    current["_files"].append({
                        "name": part,
                        "path": f['file_path'],
                        "type": f['file_type'],
                        "size": f['file_size'],
                        "indexed_at": f['indexed_at']
                    })
                else:
                    # It's a directory
                    if part not in current:
                        current[part] = {}
                    current = current[part]
        
        return self._tree_to_list(tree)
    
    def _tree_to_list(self, tree: Dict) -> List[Dict]:
        """Convert tree dict to list format for JSON"""
        result = []
        
        # Add files first
        if "_files" in tree:
            for f in sorted(tree["_files"], key=lambda x: x["name"]):
                result.append({
                    "type": "file",
                    "name": f["name"],
                    "path": f["path"],
                    "file_type": f["type"],
                    "size": f["size"],
                    "indexed_at": f["indexed_at"]
                })
        
        # Add subdirectories
        for key, value in sorted(tree.items()):
            if key != "_files":
                result.append({
                    "type": "directory",
                    "name": key,
                    "children": self._tree_to_list(value)
                })
        
        return result
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about indexed files"""
        with sqlite3.connect(self.db_path) as conn:
            total_files = conn.execute(
                "SELECT COUNT(*) FROM indexed_files"
            ).fetchone()[0]
            total_size = conn.execute(
                "SELECT SUM(file_size) FROM indexed_files"
            ).fetchone()[0] or 0
            folder_count = conn.execute(
                "SELECT COUNT(DISTINCT folder_path) FROM indexed_files"
            ).fetchone()[0]
            
            # Get file type distribution
            type_counts = conn.execute("""
                SELECT file_type, COUNT(*) 
                FROM indexed_files 
                GROUP BY file_type
            """).fetchall()
            
            return {
                "total_files": total_files,
                "total_size_bytes": total_size,
                "folder_count": folder_count,
                "file_types": {t: c for t, c in type_counts}
            }
    
    def get_detailed_stats(self) -> Dict[str, Any]:
        """Get detailed statistics with file type breakdown and sizes"""
        with sqlite3.connect(self.db_path) as conn:
            # Total counts
            total_files = conn.execute(
                "SELECT COUNT(*) FROM indexed_files"
            ).fetchone()[0]
            total_size = conn.execute(
                "SELECT SUM(file_size) FROM indexed_files"
            ).fetchone()[0] or 0
            folder_count = conn.execute(
                "SELECT COUNT(DISTINCT folder_path) FROM indexed_files"
            ).fetchone()[0]
            
            # Get file type distribution with sizes
            type_stats = conn.execute("""
                SELECT file_type, COUNT(*), SUM(file_size) 
                FROM indexed_files 
                GROUP BY file_type
            """).fetchall()
            
            # Build type breakdown
            type_breakdown = {}
            for file_type, count, size in type_stats:
                type_breakdown[file_type] = {
                    "count": count,
                    "size_bytes": size or 0,
                    "size_human": self._format_size(size or 0)
                }
            
            return {
                "total_files": total_files,
                "total_size_bytes": total_size,
                "total_size_human": self._format_size(total_size),
                "folder_count": folder_count,
                "type_breakdown": type_breakdown
            }
    
    def _format_size(self, size_bytes: int) -> str:
        """Format bytes to human-readable size"""
        if size_bytes == 0:
            return "0 B"
        units = ["B", "KB", "MB", "GB", "TB"]
        i = 0
        while size_bytes >= 1024 and i < len(units) - 1:
            size_bytes /= 1024
            i += 1
        return f"{size_bytes:.1f} {units[i]}"

