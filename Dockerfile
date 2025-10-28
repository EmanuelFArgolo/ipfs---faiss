# Dockerfile for IPFS + FAISS Document Indexer with TF-IDF vectorization

FROM python:3.11-slim

# Install system dependencies
RUN apt-get update && apt-get install -y \
    wget \
    curl \
    tar \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install IPFS (Kubo/go-ipfs)
ENV IPFS_VERSION=v0.24.0
RUN cd /tmp && \
    wget https://dist.ipfs.tech/kubo/${IPFS_VERSION}/kubo_${IPFS_VERSION}_linux-amd64.tar.gz && \
    tar -xvzf kubo_${IPFS_VERSION}_linux-amd64.tar.gz && \
    cd kubo && \
    bash install.sh && \
    cd .. && \
    rm -rf kubo kubo_${IPFS_VERSION}_linux-amd64.tar.gz

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Download NLTK data (lightweight, only punkt tokenizer)
RUN python -c "import nltk; nltk.download('punkt', download_dir='/usr/local/share/nltk_data')"

# Copy application code
COPY app/ ./app/

# Copy entrypoint script
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# Create data directories
RUN mkdir -p /data/ipfs /data/faiss /data/registry

# Expose ports
# 5001: IPFS API
# 8080: IPFS Gateway
# 4001: IPFS Swarm
# 8000: FastAPI application
EXPOSE 5001 8080 4001 8000

# Set environment variables
ENV IPFS_PATH=/data/ipfs
ENV IPFS_API_URL=http://localhost:5001
ENV FAISS_INDEX_PATH=/data/faiss/index.faiss
ENV REGISTRY_DB_PATH=/data/registry/registry.db
ENV PYTHONUNBUFFERED=1

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Use entrypoint script
ENTRYPOINT ["/entrypoint.sh"]
