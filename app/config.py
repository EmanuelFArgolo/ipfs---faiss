"""Configuration management for the application"""
import os
from dataclasses import dataclass
from typing import Optional


@dataclass
class Config:
    """Application configuration"""
    
    # IPFS Configuration
    ipfs_api_url: str = os.getenv("IPFS_API_URL", "http://localhost:5001")
    ipfs_pubsub_topic: str = os.getenv("IPFS_PUBSUB_TOPIC", "local-doc-indexing")
    ipfs_poll_interval: int = int(os.getenv("IPFS_POLL_INTERVAL", "30"))
    
    # FAISS Configuration
    faiss_index_path: str = os.getenv("FAISS_INDEX_PATH", "/data/faiss/index.faiss")
    vectorizer_type: str = os.getenv("VECTORIZER_TYPE", "tfidf")
    vectorizer_max_features: int = int(os.getenv("VECTORIZER_MAX_FEATURES", "5000"))
    vectorizer_path: str = os.getenv("VECTORIZER_PATH", "/data/faiss/vectorizer.pkl")
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "256"))
    
    # Registry Configuration
    registry_db_path: str = os.getenv("REGISTRY_DB_PATH", "/data/registry/registry.db")
    
    # API Configuration
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))
    top_k_results: int = int(os.getenv("TOP_K_RESULTS", "5"))
    
    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    def __post_init__(self):
        """Ensure directories exist"""
        os.makedirs(os.path.dirname(self.faiss_index_path), exist_ok=True)
        os.makedirs(os.path.dirname(self.registry_db_path), exist_ok=True)


config = Config()
