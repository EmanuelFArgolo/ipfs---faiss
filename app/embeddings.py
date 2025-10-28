"""Embedding generation using TF-IDF vectorization"""
import logging
import os
import numpy as np
import joblib
from typing import List, Optional
from sklearn.feature_extraction.text import TfidfVectorizer

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Generate embeddings for text using TF-IDF vectorization"""
    
    def __init__(self, max_features: int = 5000, vectorizer_path: Optional[str] = None):
        """
        Initialize the TF-IDF vectorizer
        
        Args:
            max_features: Maximum number of features (vocabulary size)
            vectorizer_path: Path to save/load the vectorizer
        """
        self.max_features = max_features
        self.vectorizer_path = vectorizer_path
        self.vectorizer = None
        self.is_fitted = False
        
        # Try to load existing vectorizer
        if vectorizer_path and os.path.exists(vectorizer_path):
            try:
                self.vectorizer = joblib.load(vectorizer_path)
                self.is_fitted = True
                logger.info(f"Loaded existing vectorizer from {vectorizer_path}")
                logger.info(f"Vocabulary size: {len(self.vectorizer.vocabulary_)}")
            except Exception as e:
                logger.warning(f"Failed to load vectorizer: {e}. Creating new one.")
                self._create_vectorizer()
        else:
            self._create_vectorizer()
    
    def _create_vectorizer(self):
        """Create a new TF-IDF vectorizer"""
        self.vectorizer = TfidfVectorizer(
            max_features=self.max_features,
            lowercase=True,
            stop_words='english',
            ngram_range=(1, 2),  # Unigrams and bigrams
            min_df=1,  # Minimum document frequency (absolute count)
            max_df=1.0,  # Accept all terms (changed from 0.95 for small datasets)
            sublinear_tf=True,  # Use sublinear term frequency scaling
            norm='l2'  # L2 normalization
        )
        self.is_fitted = False
        logger.info(f"Created new TF-IDF vectorizer with max_features={self.max_features}")
    
    def _ensure_fitted(self, texts: List[str]):
        """Ensure vectorizer is fitted on some data"""
        if not self.is_fitted:
            logger.info("Fitting vectorizer on provided texts...")
            # Fit on the provided texts
            self.vectorizer.fit(texts)
            self.is_fitted = True
            
            # Save if path is provided
            if self.vectorizer_path:
                self._save_vectorizer()
    
    def _save_vectorizer(self):
        """Save the vectorizer to disk"""
        if self.vectorizer_path and self.is_fitted:
            try:
                os.makedirs(os.path.dirname(self.vectorizer_path), exist_ok=True)
                joblib.dump(self.vectorizer, self.vectorizer_path)
                logger.info(f"Saved vectorizer to {self.vectorizer_path}")
            except Exception as e:
                logger.error(f"Failed to save vectorizer: {e}")
    
    def generate_embedding(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text
        
        Args:
            text: Input text
        
        Returns:
            Numpy array of embeddings
        """
        if not text or not text.strip():
            # Return zero vector for empty text
            return np.zeros(self.max_features, dtype=np.float32)
        
        # Fit on this text if not fitted yet
        if not self.is_fitted:
            self._ensure_fitted([text])
        
        try:
            embedding = self.vectorizer.transform([text]).toarray()[0]
            return embedding.astype(np.float32)
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return np.zeros(self.max_features, dtype=np.float32)
    
    def generate_embeddings(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """
        Generate embeddings for multiple texts
        
        Args:
            texts: List of input texts
            batch_size: Not used in TF-IDF, kept for API compatibility
        
        Returns:
            Numpy array of embeddings (shape: [num_texts, max_features])
        """
        if not texts:
            return np.array([], dtype=np.float32).reshape(0, self.max_features)
        
        # Ensure vectorizer is fitted
        self._ensure_fitted(texts)
        
        # Handle empty texts
        processed_texts = [t if t.strip() else " " for t in texts]
        
        try:
            # Transform all texts at once
            embeddings = self.vectorizer.transform(processed_texts).toarray()
            
            # Update and save after processing batch
            if self.vectorizer_path:
                # Optionally partial_fit to update vocabulary
                # For now, we keep the vocabulary fixed after first fit
                pass
            
            return embeddings.astype(np.float32)
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            return np.zeros((len(texts), self.max_features), dtype=np.float32)
    
    def get_dimension(self) -> int:
        """Get the embedding dimension (vocabulary size)"""
        if self.is_fitted:
            return len(self.vectorizer.vocabulary_)
        return self.max_features
