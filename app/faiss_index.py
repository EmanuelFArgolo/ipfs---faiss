"""FAISS index management for vector similarity search"""
import logging
import os
import numpy as np
import faiss
from typing import List, Tuple
from pathlib import Path
import time

logger = logging.getLogger(__name__)


class FAISSIndex:
    """Manages FAISS index for embedding similarity search"""
    
    def __init__(self, index_path: str, dimension: int):
        """
        Initialize FAISS index
        
        Args:
            index_path: Path to save/load the index
            dimension: Dimension of embeddings
        """
        self.index_path = index_path
        self.dimension = dimension
        self.index = None
        self.current_id = 0
        logger.debug(f"FAISSIndex init path={self.index_path} dim={self.dimension}")

        self._load_or_create_index()
    
    def _load_or_create_index(self):
        """Load existing index or create new one"""
        if os.path.exists(self.index_path):
            try:
                self.index = faiss.read_index(self.index_path)
                self.current_id = self.index.ntotal
                logger.info(f"Loaded existing FAISS index with {self.current_id} vectors")
            except Exception as e:
                logger.error(f"Error loading index: {e}. Creating new index.")
                self._create_new_index()
        else:
            self._create_new_index()
    
    def _create_new_index(self):
        """Create a new FAISS index"""
        # Use IndexFlatL2 for exact search (cosine similarity via normalization)
        # For larger datasets, consider IndexIVFFlat or IndexHNSWFlat
        self.index = faiss.IndexFlatL2(self.dimension)
        self.current_id = 0
        logger.info(f"Created new FAISS index with dimension {self.dimension}")
    
    def add_embeddings(self, embeddings: np.ndarray) -> List[int]:
        """
        Add embeddings to the index
        
        Args:
            embeddings: Numpy array of shape (n, dimension)
        
        Returns:
            List of assigned IDs
        """
        if embeddings.shape[0] == 0:
            logger.debug("add_embeddings called with empty array")
            return []
        
        logger.debug(f"add_embeddings embeddings shape={embeddings.shape}")

        # If dimension doesn't match and index is empty, recreate with new dimension
        if embeddings.shape[1] != self.dimension:
            if self.index.ntotal == 0:
                logger.warning(
                    f"Recreating index with dimension {embeddings.shape[1]} "
                    f"(was {self.dimension})"
                )
                self.dimension = embeddings.shape[1]
                self._create_new_index()
            else:
                raise ValueError(
                    f"Embedding dimension {embeddings.shape[1]} doesn't match "
                    f"index dimension {self.dimension}. Index already has {self.index.ntotal} vectors."
                )
        
        # Normalize embeddings for cosine similarity
        t0 = time.perf_counter()
        faiss.normalize_L2(embeddings)
        t1 = time.perf_counter()
        logger.debug(f"Normalization done in {(t1 - t0)*1000:.2f}ms")

        # Add to index
        start_id = self.current_id
        self.index.add(embeddings)
        self.current_id = self.index.ntotal
        
        # Return list of assigned IDs
        ids = list(range(start_id, self.current_id))
        logger.info(f"Added {len(ids)} embeddings to index. Total: {self.current_id}")
        
        return ids
    
    def search(self, query_embedding: np.ndarray, k: int = 5) -> Tuple[np.ndarray, np.ndarray]:
        """
        Search for similar embeddings
        
        Args:
            query_embedding: Query vector of shape (dimension,)
            k: Number of results to return
        
        Returns:
            Tuple of (distances, indices)
            distances: Similarity scores (lower is better for L2)
            indices: Indices of similar embeddings
        """
        if self.index.ntotal == 0:
            logger.warning("Index is empty, no results to return")
            return np.array([]), np.array([])
        
        logger.debug(f"search k={k} query_shape={query_embedding.shape}")
        # Reshape to (1, dimension) if needed
        if query_embedding.ndim == 1:
            query_embedding = query_embedding.reshape(1, -1)
        
        # Normalize query for cosine similarity
        faiss.normalize_L2(query_embedding)
        
        # Limit k to available vectors
        k = min(k, self.index.ntotal)
        
        # Search
        t0 = time.perf_counter()
        distances, indices = self.index.search(query_embedding, k)
        t1 = time.perf_counter()
        logger.debug(f"FAISS search in {(t1 - t0)*1000:.2f}ms -> {len(indices[0])} hits")

        # Convert L2 distances to similarity scores (1 - distance/2)
        # For normalized vectors: cosine_similarity = 1 - L2_distance^2/2
        similarities = 1 - (distances[0] / 2)
        
        return similarities, indices[0]
    
    def save(self):
        """Save the index to disk"""
        try:
            # Ensure directory exists
            os.makedirs(os.path.dirname(self.index_path), exist_ok=True)
            faiss.write_index(self.index, self.index_path)
            logger.info(f"Saved FAISS index to {self.index_path}")
        except Exception as e:
            logger.error(f"Error saving index: {e}")
    
    def get_total_vectors(self) -> int:
        """Get total number of vectors in index"""
        total = self.index.ntotal if self.index else 0
        logger.debug(f"get_total_vectors -> {total}")
        return total
