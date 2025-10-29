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
    embedding_model_name: str = os.getenv("EMBEDDING_MODEL_NAME", "paraphrase-multilingual-MiniLM-L12-v2")
    embedding_dimension: int = int(os.getenv("EMBEDDING_DIMENSION", "384"))
    chunk_size: int = int(os.getenv("CHUNK_SIZE", "256"))
    # Registry Configuration
    registry_db_path: str = os.getenv("REGISTRY_DB_PATH", "/data/registry/registry.db")
    
    # API Configuration
    api_host: str = os.getenv("API_HOST", "0.0.0.0")
    api_port: int = int(os.getenv("API_PORT", "8000"))
    top_k_results: int = int(os.getenv("TOP_K_RESULTS", "5"))
    
    # Logging
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    http_debug: bool = os.getenv("LOG_HTTP_DEBUG", "0") == "1"
    log_file: Optional[str] = os.getenv("LOG_FILE")
    log_request_body: bool = os.getenv("LOG_REQUEST_BODY", "0") == "1"
    log_response_body: bool = os.getenv("LOG_RESPONSE_BODY", "0") == "1"
    log_max_body_bytes: int = int(os.getenv("LOG_MAX_BODY_BYTES", "2048"))

    def __post_init__(self):
        """Ensure directories exist and normalize values"""
        os.makedirs(os.path.dirname(self.faiss_index_path), exist_ok=True)
        os.makedirs(os.path.dirname(self.registry_db_path), exist_ok=True)
        # Normalize log level to upper for downstream uses
        self.log_level = self.log_level.upper()
        # Ensure log directory exists if file is set
        if self.log_file:
            try:
                os.makedirs(os.path.dirname(self.log_file), exist_ok=True)
            except Exception:
                pass


config = Config()
