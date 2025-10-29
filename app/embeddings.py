"""Embedding generation using Sentence-Transformers"""
import logging
import numpy as np
from typing import List
from sentence_transformers import SentenceTransformer
import time

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Generate semantic embeddings for text using Sentence-Transformers"""

    def __init__(self, model_name: str, dimension: int):
        """
        Initialize the SentenceTransformer model

        Args:
            model_name: Name of the model from HuggingFace (e.g., 'paraphrase-multilingual-MiniLM-L12-v2')
            dimension: Expected dimension of the model
        """
        self.dimension = dimension

        try:
            logger.info(f"Loading SentenceTransformer model '{model_name}'...")
            t0 = time.perf_counter()
            # Isso fará o download do modelo na primeira vez que for executado
            # (requer internet no container na primeira inicialização)
            self.model = SentenceTransformer(model_name)
            t1 = time.perf_counter()
            logger.info(f"Model loaded in {(t1 - t0)*1000:.2f}ms")

            # Verificação de segurança (confirma se a dimensão no config.py está correta)
            test_dim = self.model.get_sentence_embedding_dimension()
            if test_dim != self.dimension:
                logger.warning(
                    f"Model dimension mismatch! Config says {self.dimension} "
                    f"but model '{model_name}' has {test_dim}. "
                    f"Using model dimension: {test_dim}"
                )
                self.dimension = test_dim

            logger.info(f"Loaded SentenceTransformer model: {model_name}")
            logger.info(f"Embedding dimension: {self.dimension}")

        except Exception as e:
            logger.error(f"Failed to load SentenceTransformer model '{model_name}': {e}", exc_info=True)
            logger.error("A internet é necessária para baixar o modelo na primeira execução.")
            raise

    def generate_embedding(self, text: str) -> np.ndarray:
        """
        Generate embedding for a single text

        Args:
            text: Input text

        Returns:
            Numpy array of embeddings
        """
        if not text or not text.strip():
            # Retorna um vetor de zeros se o texto for vazio
            logger.debug("generate_embedding received empty text; returning zeros")
            return np.zeros(self.dimension, dtype=np.float32)

        try:
            t0 = time.perf_counter()
            # .encode() gera o embedding
            embedding = self.model.encode(text, convert_to_numpy=True)
            t1 = time.perf_counter()
            logger.debug(f"Single embedding generated in {(t1 - t0)*1000:.2f}ms")
            return embedding.astype(np.float32)
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
            return np.zeros(self.dimension, dtype=np.float32)

    def generate_embeddings(self, texts: List[str], batch_size: int = 32) -> np.ndarray:
        """
        Generate embeddings for multiple texts

        Args:
            texts: List of input texts
            batch_size: Batch size for encoding

        Returns:
            Numpy array of embeddings (shape: [num_texts, dimension])
        """
        if not texts:
            logger.debug("generate_embeddings received empty list")
            return np.array([], dtype=np.float32).reshape(0, self.dimension)

        # Garante que textos vazios sejam tratados como um espaço
        processed_texts = [t if t and t.strip() else " " for t in texts]

        try:
            # .encode() lida com lotes (batches) nativamente
            t0 = time.perf_counter()
            embeddings = self.model.encode(
                processed_texts,
                batch_size=batch_size,
                convert_to_numpy=True,
                show_progress_bar=False  # Desativa a barra de progresso para logs mais limpos
            )
            t1 = time.perf_counter()
            logger.debug(
                f"Batch embeddings generated in {(t1 - t0)*1000:.2f}ms count={len(processed_texts)} batch_size={batch_size}"
            )
            return embeddings.astype(np.float32)
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            return np.zeros((len(texts), self.dimension), dtype=np.float32)

    def get_dimension(self) -> int:
        """Get the embedding dimension"""
        return self.dimension