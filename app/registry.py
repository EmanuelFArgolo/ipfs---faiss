"""Registry management with SQLite"""
import sqlite3
import logging
from typing import List, Dict, Optional
from contextlib import contextmanager
from datetime import datetime

logger = logging.getLogger(__name__)


class Registry:
    """Manages the document registry database"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_db()
    
    @contextmanager
    def _get_connection(self):
        """Context manager for database connections"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        except Exception as e:
            conn.rollback()
            raise e
        finally:
            conn.close()
    
    def _init_db(self):
        """Initialize database schema"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            # Table for processed CIDs
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS processed_cids (
                    cid TEXT PRIMARY KEY,
                    filename TEXT,
                    file_size INTEGER,
                    processed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Table for embeddings metadata
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    cid TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    excerpt TEXT NOT NULL,
                    chunk_index INTEGER NOT NULL,
                    faiss_id INTEGER NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (cid) REFERENCES processed_cids(cid)
                )
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_cid ON embeddings(cid)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_faiss_id ON embeddings(faiss_id)
            """)
            
            logger.info(f"Database initialized at {self.db_path}")
    
    def is_cid_processed(self, cid: str) -> bool:
        """Check if a CID has already been processed"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT 1 FROM processed_cids WHERE cid = ?", (cid,))
            return cursor.fetchone() is not None
    
    def mark_cid_processed(self, cid: str, filename: str, file_size: int):
        """Mark a CID as processed"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                "INSERT OR IGNORE INTO processed_cids (cid, filename, file_size) VALUES (?, ?, ?)",
                (cid, filename, file_size)
            )
            logger.info(f"Marked CID {cid} as processed")
    
    def add_embedding(self, cid: str, filename: str, excerpt: str, 
                     chunk_index: int, faiss_id: int):
        """Add an embedding record"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """INSERT INTO embeddings (cid, filename, excerpt, chunk_index, faiss_id)
                   VALUES (?, ?, ?, ?, ?)""",
                (cid, filename, excerpt, chunk_index, faiss_id)
            )
    
    def get_embedding_by_faiss_id(self, faiss_id: int) -> Optional[Dict]:
        """Get embedding metadata by FAISS ID"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute(
                """SELECT cid, filename, excerpt, chunk_index
                   FROM embeddings WHERE faiss_id = ?""",
                (faiss_id,)
            )
            row = cursor.fetchone()
            if row:
                return {
                    "cid": row["cid"],
                    "filename": row["filename"],
                    "excerpt": row["excerpt"],
                    "chunk_index": row["chunk_index"]
                }
            return None
    
    def get_stats(self) -> Dict:
        """Get registry statistics"""
        with self._get_connection() as conn:
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) as count FROM processed_cids")
            cids_count = cursor.fetchone()["count"]
            
            cursor.execute("SELECT COUNT(*) as count FROM embeddings")
            embeddings_count = cursor.fetchone()["count"]
            
            return {
                "processed_cids": cids_count,
                "total_embeddings": embeddings_count
            }
