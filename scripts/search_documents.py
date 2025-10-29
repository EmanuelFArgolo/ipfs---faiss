#!/usr/bin/env python3
"""
Script para buscar documentos indexados

Uso:
    python search_documents.py "machine learning"
    python search_documents.py "python tutorial" --top-k 10
"""
import argparse
import sys
import requests
from typing import Dict
import logging
from pathlib import Path

# Setup logging similar to app
try:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.logging_config import setup_logging
    from app.config import config as app_config
    setup_logging(level=app_config.log_level)
except Exception:
    logging.basicConfig(level=logging.DEBUG)

logger = logging.getLogger(__name__)


def search_documents(query: str, api_url: str, top_k: int = 5) -> Dict:
    """
    Busca documentos similares à query
    
    Args:
        query: Texto da busca
        api_url: URL da API
        top_k: Número de resultados
    
    Returns:
        Resposta da API
    """
    logger.debug(f"POST {api_url}/search query_len={len(query)} top_k={top_k}")
    response = requests.post(
        f"{api_url}/search",
        json={"query": query, "top_k": top_k},
        timeout=30
    )
    logger.debug(f"/search status={response.status_code}")
    response.raise_for_status()
    return response.json()


def print_results(data: Dict):
    """Imprime os resultados de forma formatada"""
    results = data.get('results', [])
    query = data.get('query', '')
    total = data.get('total_results', 0)
    
    logger.info(f"Busca: '{query}' | total={total}")

    if not results:
        logger.warning("Nenhum resultado encontrado.")
        logger.info("Dicas: verifique /health e publique documentos")
        return
    
    for i, result in enumerate(results, 1):
        logger.info(
            f"Resultado {i} arquivo={result['filename']} cid={result['cid']} score={result['score']:.4f}"
        )

        # Formatar excerto
        excerpt = result['excerpt']
        max_length = 200
        if len(excerpt) > max_length:
            excerpt = excerpt[:max_length] + "..."
        logger.debug(f"Trecho: {excerpt}")


def check_health(api_url: str) -> Dict:
    """Verifica o status da API"""
    logger.debug(f"GET {api_url}/health")
    response = requests.get(f"{api_url}/health", timeout=5)
    logger.debug(f"/health status={response.status_code}")
    response.raise_for_status()
    return response.json()


def main():
    parser = argparse.ArgumentParser(
        description="Busca semântica em documentos indexados"
    )
    parser.add_argument(
        'query',
        type=str,
        help="Texto da busca"
    )
    parser.add_argument(
        '--api-url',
        default='http://localhost:8000',
        help="URL da API (padrão: http://localhost:8000)"
    )
    parser.add_argument(
        '--top-k',
        type=int,
        default=5,
        help="Número de resultados (padrão: 5)"
    )
    parser.add_argument(
        '--show-health',
        action='store_true',
        help="Mostrar status do sistema antes de buscar"
    )
    parser.add_argument(
        '--log-level',
        default=None,
        help="Nível de log para o script"
    )

    args = parser.parse_args()

    if args.log_level:
        logging.getLogger().setLevel(args.log_level.upper())

    try:
        # Verificar health se solicitado
        if args.show_health:
            health = check_health(args.api_url)
            logger.info(
                f"Status: {health.get('status')} | IPFS: {health.get('ipfs_connected')} | "
                f"Docs: {health.get('total_documents')} | Embeddings: {health.get('total_embeddings')} | "
                f"FAISS: {health.get('faiss_vectors')}"
            )

        # Realizar busca
        logger.info(f"Buscando por: '{args.query}'...")
        results = search_documents(args.query, args.api_url, args.top_k)
        
        # Imprimir resultados
        print_results(results)
        
    except requests.exceptions.ConnectionError:
        logger.error(f"Não foi possível conectar à API em {args.api_url}")
        logger.info("Verifique se o container está rodando: docker-compose ps; docker-compose logs -f")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        logger.error(f"Erro HTTP: {e}")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Erro: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
