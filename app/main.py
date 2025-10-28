"""Main FastAPI application"""
import logging
import asyncio
import threading
from contextlib import asynccontextmanager
from typing import List, Dict, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .config import config
from .registry import Registry
from .text_extractor import TextExtractor, chunk_text
from .embeddings import EmbeddingGenerator
from .faiss_index import FAISSIndex
from .ipfs_monitor import IPFSMonitor

# Configure logging
logging.basicConfig(
    level=config.log_level.upper(),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Global instances
registry: Optional[Registry] = None
embedding_generator: Optional[EmbeddingGenerator] = None
faiss_index: Optional[FAISSIndex] = None
ipfs_monitor: Optional[IPFSMonitor] = None
monitor_task: Optional[asyncio.Task] = None


class SearchRequest(BaseModel):
    """Search request model"""
    query: str
    top_k: Optional[int] = None


class SearchResult(BaseModel):
    """Search result model"""
    cid: str
    filename: str
    score: float
    excerpt: str


class SearchResponse(BaseModel):
    """Search response model"""
    results: List[SearchResult]
    query: str
    total_results: int


class HealthResponse(BaseModel):
    """Health check response model"""
    status: str
    ipfs_connected: bool
    total_documents: int
    total_embeddings: int
    faiss_vectors: int


class IndexRequest(BaseModel):
    """Request to index a document"""
    cid: str
    filename: str


class IndexResponse(BaseModel):
    """Response after indexing a document"""
    success: bool
    message: str
    cid: str
    chunks_indexed: int


async def process_document(cid: str, filename: str):
    """
    Process a document: extract text, generate embeddings, index
    
    Args:
        cid: IPFS content identifier
        filename: Document filename
    
    Returns:
        dict: Processing result with chunks count
    """
    global registry, embedding_generator, faiss_index, ipfs_monitor
    
    try:
        logger.info(f"Processing document: {cid} ({filename})")
        
        # Check if already processed
        if registry.is_cid_processed(cid):
            logger.info(f"CID {cid} already processed, skipping")
            return {"chunks": 0, "already_processed": True}
        
        # Check if file type is supported
        if not TextExtractor.is_supported(filename):
            logger.warning(f"Unsupported file type: {filename}")
            return {"chunks": 0, "error": "Unsupported file type"}
        
        # Retrieve content from IPFS
        content = ipfs_monitor.get_content(cid)
        if not content:
            logger.error(f"Failed to retrieve content for {cid}")
            return {"chunks": 0, "error": "Failed to retrieve content"}
        
        # Extract text
        text = TextExtractor.extract_text(content, filename)
        if not text or not text.strip():
            logger.warning(f"No text extracted from {cid}")
            return {"chunks": 0, "error": "No text extracted"}
        
        logger.info(f"Extracted {len(text)} characters from {filename}")
        
        # Chunk text
        chunks = chunk_text(text, chunk_size=config.chunk_size)
        if not chunks:
            logger.warning(f"No chunks generated from {cid}")
            return {"chunks": 0, "error": "No chunks generated"}
        
        logger.info(f"Generated {len(chunks)} chunks from {filename}")
        
        # Generate embeddings
        embeddings = embedding_generator.generate_embeddings(chunks)
        
        # Add to FAISS index
        faiss_ids = faiss_index.add_embeddings(embeddings)
        
        # Update registry
        for i, (chunk, faiss_id) in enumerate(zip(chunks, faiss_ids)):
            registry.add_embedding(
                cid=cid,
                filename=filename,
                excerpt=chunk[:500],  # Store first 500 chars
                chunk_index=i,
                faiss_id=faiss_id
            )
        
        # Mark CID as processed
        registry.mark_cid_processed(cid, filename, len(content))
        
        # Save FAISS index
        faiss_index.save()
        
        logger.info(f"Successfully processed {cid}: {len(chunks)} chunks indexed")
        
        return {"chunks": len(chunks), "success": True}
        
    except Exception as e:
        logger.error(f"Error processing document {cid}: {e}", exc_info=True)
        return {"chunks": 0, "error": str(e)}


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global registry, embedding_generator, faiss_index, ipfs_monitor, monitor_task
    
    logger.info("Starting application...")
    
    # Initialize components
    try:
        # Registry
        registry = Registry(config.registry_db_path)
        logger.info("Registry initialized")
        
        # Embedding generator (TF-IDF)
        embedding_generator = EmbeddingGenerator(
            max_features=config.vectorizer_max_features,
            vectorizer_path=config.vectorizer_path
        )
        logger.info("TF-IDF vectorizer initialized")
        
        # FAISS index
        faiss_index = FAISSIndex(
            config.faiss_index_path,
            embedding_generator.get_dimension()
        )
        logger.info("FAISS index initialized")
        
        # IPFS monitor
        ipfs_monitor = IPFSMonitor(
            config.ipfs_api_url,
            config.ipfs_pubsub_topic,
            config.ipfs_poll_interval
        )
        
        # Wait for IPFS to be ready
        logger.info("Waiting for IPFS connection...")
        max_retries = 30
        for i in range(max_retries):
            if ipfs_monitor.check_connection():
                break
            if i < max_retries - 1:
                logger.info(f"IPFS not ready, retrying in 2 seconds... ({i+1}/{max_retries})")
                await asyncio.sleep(2)
        else:
            logger.warning("IPFS connection timeout, continuing anyway...")
        
        logger.info("Application components initialized successfully")
        
        # TODO: PubSub temporarily disabled to prevent blocking
        # Will be re-enabled with proper async handling
        logger.warning("IPFS PubSub monitoring is currently disabled")
        logger.info("You can manually publish documents using the API or scripts")
        
    except Exception as e:
        logger.error(f"Failed to start application: {e}", exc_info=True)
        raise
    
    yield
    
    # Cleanup
    logger.info("Shutting down application...")
    if ipfs_monitor:
        ipfs_monitor.stop()
    if monitor_task:
        monitor_task.cancel()
        try:
            await monitor_task
        except asyncio.CancelledError:
            pass
    if faiss_index:
        faiss_index.save()
    logger.info("Application shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="IPFS + FAISS Document Indexer",
    description="Local document indexing and semantic search using IPFS and FAISS",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    ipfs_connected = ipfs_monitor.check_connection() if ipfs_monitor else False
    stats = registry.get_stats() if registry else {"processed_cids": 0, "total_embeddings": 0}
    faiss_vectors = faiss_index.get_total_vectors() if faiss_index else 0
    
    return HealthResponse(
        status="healthy" if ipfs_connected else "degraded",
        ipfs_connected=ipfs_connected,
        total_documents=stats["processed_cids"],
        total_embeddings=stats["total_embeddings"],
        faiss_vectors=faiss_vectors
    )


@app.post("/index", response_model=IndexResponse)
async def index_document(request: IndexRequest):
    """
    Manually index a document from IPFS
    
    Args:
        request: CID and filename of the document to index
    
    Returns:
        Indexing result
    """
    try:
        # Check if already processed
        if registry.is_cid_processed(request.cid):
            return IndexResponse(
                success=False,
                message="Document already indexed",
                cid=request.cid,
                chunks_indexed=0
            )
        
        # Process the document
        result = await process_document(request.cid, request.filename)
        
        return IndexResponse(
            success=True,
            message="Document indexed successfully",
            cid=request.cid,
            chunks_indexed=result.get('chunks', 0)
        )
    
    except Exception as e:
        logger.error(f"Error indexing document: {e}", exc_info=True)
        return IndexResponse(
            success=False,
            message=f"Error: {str(e)}",
            cid=request.cid,
            chunks_indexed=0
        )


@app.post("/search", response_model=SearchResponse)
async def search_documents(request: SearchRequest):
    """
    Search for documents similar to the query
    
    Args:
        request: Search request with query and optional top_k
    
    Returns:
        Search results with similar document excerpts
    """
    if not request.query or not request.query.strip():
        raise HTTPException(status_code=400, detail="Query cannot be empty")
    
    if not embedding_generator or not faiss_index or not registry:
        raise HTTPException(status_code=503, detail="Service not fully initialized")
    
    if faiss_index.get_total_vectors() == 0:
        return SearchResponse(
            results=[],
            query=request.query,
            total_results=0
        )
    
    try:
        # Generate query embedding
        query_embedding = embedding_generator.generate_embedding(request.query)
        
        # Search FAISS index
        k = request.top_k or config.top_k_results
        similarities, indices = faiss_index.search(query_embedding, k=k)
        
        # Retrieve metadata from registry
        results = []
        for score, idx in zip(similarities, indices):
            metadata = registry.get_embedding_by_faiss_id(int(idx))
            if metadata:
                results.append(SearchResult(
                    cid=metadata["cid"],
                    filename=metadata["filename"],
                    score=float(score),
                    excerpt=metadata["excerpt"]
                ))
        
        return SearchResponse(
            results=results,
            query=request.query,
            total_results=len(results)
        )
        
    except Exception as e:
        logger.error(f"Search error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "IPFS + FAISS Document Indexer",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "search": "/search (POST)",
            "docs": "/docs"
        }
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=config.api_host,
        port=config.api_port,
        log_level=config.log_level.lower()
    )
