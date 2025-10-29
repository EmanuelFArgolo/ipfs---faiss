#!/usr/bin/env python3
"""
Script para adicionar e publicar documentos no IPFS + FAISS Indexer

Uso:
    python publish_document.py arquivo.pdf
    python publish_document.py arquivo.txt --ipfs-url http://localhost:5001
"""
import argparse
import json
import sys
from pathlib import Path
import requests
import base64
import logging
from typing import Optional

# Attempt to reuse app logging setup if available
try:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.logging_config import setup_logging
    from app.config import config as app_config
    setup_logging(level=app_config.log_level)
except Exception:
    logging.basicConfig(level=logging.DEBUG)

logger = logging.getLogger(__name__)


def _encode_topic(topic: str) -> str:
    """Codifica o tópico no formato multibase base64url (prefixo 'u')."""
    b64 = base64.urlsafe_b64encode(topic.encode("utf-8")).decode("ascii").rstrip("=")
    return f"u{b64}"


def add_to_ipfs(file_path: Path, ipfs_url: str) -> str:
    """
    Adiciona arquivo ao IPFS e retorna o CID
    
    Args:
        file_path: Caminho do arquivo
        ipfs_url: URL da API IPFS
    
    Returns:
        CID do arquivo
    """
    logger.info(f"Adicionando {file_path.name} ao IPFS...")

    with open(file_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(
            f"{ipfs_url}/api/v0/add",
            files=files,
            timeout=60
        )
        logger.debug(f"/add status={response.status_code}")
        response.raise_for_status()
    
    cid = response.json()['Hash']
    logger.info(f"Arquivo adicionado com CID: {cid}")
    return cid


def publish_to_pubsub(cid: str, filename: str, ipfs_url: str, topic: str):
    """
    Publica CID no tópico PubSub (Kubo >= 0.24)
    - topic deve ser multibase(base64url) via parâmetro 'arg'
    - mensagem deve ser enviada como arquivo multipart no campo 'data'
    """
    logger.info(f"Publicando no tópico '{topic}'...")

    message = json.dumps({
        "cid": cid,
        "filename": filename
    })

    url = f"{ipfs_url}/api/v0/pubsub/pub"
    topic_arg = _encode_topic(topic)
    files = {"data": ("data", message.encode("utf-8"), "application/octet-stream")}
    # Parâmetro 'arg' contém apenas o tópico codificado
    response = requests.post(url, params=[("arg", topic_arg)], files=files, timeout=15)
    logger.debug(f"/pub status={response.status_code}")
    response.raise_for_status()

    logger.info("Publicado com sucesso!")


def verify_indexing(cid: str, api_url: str, max_attempts: int = 10):
    """
    Verifica se o documento foi indexado
    
    Args:
        cid: Content identifier
        api_url: URL da API FastAPI
        max_attempts: Número máximo de tentativas
    """
    import time
    
    logger.info("Verificando indexação (pode levar alguns segundos)...")

    last_total = None
    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(f"{api_url}/health", timeout=5)
            if response.status_code == 200:
                data = response.json()
                total = data.get('total_documents')
                logger.info(f"Tentativa {attempt}/{max_attempts}: {total} documentos indexados")
                logger.debug(f"Health payload={data}")

                if last_total is not None and total > last_total:
                    logger.info("Detectado aumento de documentos indexados; concluindo verificação")
                    return True
                last_total = total

                if attempt > 1:
                    time.sleep(2)
        except Exception as e:
            logger.warning(f"Erro ao verificar: {e}")

        if attempt < max_attempts:
            time.sleep(3)
    
    logger.info("Timeout na verificação (isso é normal para documentos grandes)")
    return False


def main():
    parser = argparse.ArgumentParser(
        description="Adiciona e publica documentos no IPFS + FAISS Indexer"
    )
    parser.add_argument(
        'file',
        type=Path,
        help="Caminho do arquivo a ser publicado"
    )
    parser.add_argument(
        '--ipfs-url',
        default='http://localhost:5001',
        help="URL da API IPFS (padrão: http://localhost:5001)"
    )
    parser.add_argument(
        '--api-url',
        default='http://localhost:8000',
        help="URL da API FastAPI (padrão: http://localhost:8000)"
    )
    parser.add_argument(
        '--topic',
        default='local-doc-indexing',
        help="Tópico PubSub (padrão: local-doc-indexing)"
    )
    parser.add_argument(
        '--no-verify',
        action='store_true',
        help="Não verificar se foi indexado"
    )
    parser.add_argument(
        '--log-level',
        default=None,
        help="Nível de log (DEBUG, INFO, etc.)"
    )

    args = parser.parse_args()

    # Optional override log level
    if args.log_level:
        logging.getLogger().setLevel(args.log_level.upper())

    # Validar arquivo
    if not args.file.exists():
        logger.error(f"Arquivo não encontrado: {args.file}")
        sys.exit(1)
    
    if not args.file.is_file():
        logger.error(f"{args.file} não é um arquivo")
        sys.exit(1)
    
    # Verificar extensão
    supported_extensions = {'.txt', '.pdf', '.md', '.docx'}
    if args.file.suffix.lower() not in supported_extensions:
        logger.warning(f"Extensão {args.file.suffix} pode não ser suportada | suportadas={supported_extensions}")

    try:
        # Adicionar ao IPFS
        cid = add_to_ipfs(args.file, args.ipfs_url)
        
        # Publicar no PubSub
        publish_to_pubsub(cid, args.file.name, args.ipfs_url, args.topic)
        
        logger.info("Processo concluído!")
        logger.info(f"CID: {cid} | Arquivo: {args.file.name} | Tópico: {args.topic}")

        # Verificar indexação
        if not args.no_verify:
            verify_indexing(cid, args.api_url)
        
        logger.info("Dica: Use a API para buscar com POST /search {query}")

    except requests.exceptions.RequestException as e:
        logger.error(f"Erro de conexão: {e}")
        logger.info("Verifique se o container está rodando: docker-compose ps")
        sys.exit(1)
    except Exception as e:
        logger.exception(f"Erro: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
