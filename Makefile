.PHONY: help build up down restart logs logs-f clean health search publish test

# Default target
help:
	@echo "IPFS + FAISS Document Indexer - Comandos Disponíveis"
	@echo "===================================================="
	@echo ""
	@echo "  make build       - Construir a imagem Docker"
	@echo "  make up          - Iniciar o sistema"
	@echo "  make down        - Parar o sistema"
	@echo "  make restart     - Reiniciar o sistema"
	@echo "  make logs        - Ver logs"
	@echo "  make logs-f      - Seguir logs em tempo real"
	@echo "  make health      - Verificar status do sistema"
	@echo "  make clean       - Limpar volumes e containers"
	@echo "  make rebuild     - Limpar e reconstruir tudo"
	@echo "  make shell       - Abrir shell no container"
	@echo "  make ipfs-id     - Mostrar Peer ID do IPFS"
	@echo "  make test        - Publicar documento de exemplo"
	@echo ""

# Build the Docker image
build:
	docker-compose build

# Start the system
up:
	docker-compose up -d
	@echo ""
	@echo "✅ Sistema iniciado!"
	@echo "   API: http://localhost:8000"
	@echo "   Docs: http://localhost:8000/docs"
	@echo "   IPFS Gateway: http://localhost:8080"
	@echo ""
	@echo "💡 Use 'make logs-f' para ver os logs"
	@echo "💡 Use 'make health' para verificar o status"

# Stop the system
down:
	docker-compose down

# Restart the system
restart:
	docker-compose restart

# View logs
logs:
	docker-compose logs --tail=100

# Follow logs
logs-f:
	docker-compose logs -f

# Check health
health:
	@echo "Verificando status do sistema..."
	@curl -s http://localhost:8000/health | python -m json.tool || echo "❌ API não está respondendo"

# Clean everything
clean:
	docker-compose down -v
	@echo "✅ Volumes e containers removidos"

# Rebuild from scratch
rebuild: clean
	docker-compose build --no-cache
	docker-compose up -d
	@echo "✅ Sistema reconstruído do zero"

# Open shell in container
shell:
	docker exec -it ipfs-faiss-indexer /bin/bash

# Show IPFS Peer ID
ipfs-id:
	@echo "IPFS Peer ID:"
	@docker exec ipfs-faiss-indexer ipfs id -f "<id>"
	@echo ""
	@echo "Endereços:"
	@docker exec ipfs-faiss-indexer ipfs id -f "<addrs>" | head -5

# Publish example document
test:
	@echo "Publicando documento de exemplo..."
	@python scripts/publish_document.py examples/sample_document.md || \
		echo "❌ Erro: Execute 'pip install requests' ou use Docker"

# Search example
search:
	@echo "Buscando por 'machine learning'..."
	@python scripts/search_documents.py "machine learning" || \
		curl -X POST http://localhost:8000/search \
		-H "Content-Type: application/json" \
		-d '{"query": "machine learning", "top_k": 3}'
