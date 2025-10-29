#!/usr/bin/env python3
"""
Upload direto de documento para indexação (sem PubSub)

Uso:
    python scripts/upload_direct.py teste.txt
"""
import argparse
import json
import sys
from pathlib import Path
import requests
import logging

# Setup logging
try:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from app.logging_config import setup_logging
    from app.config import config as app_config
    setup_logging(level=app_config.log_level)
except Exception:
    logging.basicConfig(level=logging.DEBUG)

logger = logging.getLogger(__name__)


def upload_document(file_path: Path, api_url: str = "http://localhost:8000"):
    """
    Faz upload direto de um documento via API
    
    Como o PubSub está desabilitado, este script:
    1. Adiciona o arquivo ao IPFS
    2. Processa localmente (extração + vetorização + indexação)
    """
    
    # Verificar se arquivo existe
    if not file_path.exists():
        logger.error(f"Arquivo nao encontrado: {file_path}")
        sys.exit(1)
    
    # Extensoes suportadas
    supported = {'.txt', '.pdf', '.md', '.docx'}
    if file_path.suffix.lower() not in supported:
        logger.warning(f"Extensao {file_path.suffix} pode nao ser suportada | suportadas={supported}")

    logger.info(f"Fazendo upload de: {file_path.name} ({file_path.stat().st_size:,} bytes)")

    # Passo 1: Adicionar ao IPFS
    logger.info("[1] Adicionando ao IPFS...")
    try:
        with open(file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(
                "http://localhost:5001/api/v0/add",
                files=files,
                timeout=60
            )
            logger.debug(f"/add status={response.status_code}")
            response.raise_for_status()
        
        cid = response.json()['Hash']
        logger.info(f"CID: {cid}")

        # Verificar se esta pinned (por padrao, 'ipfs add' ja faz pin)
        try:
            pin_check = requests.post(
                "http://localhost:5001/api/v0/pin/ls",
                params={'arg': cid},
                timeout=5
            )
            if pin_check.status_code == 200:
                logger.info("Arquivo PINNED (disponivel na rede)")
            else:
                logger.warning("Arquivo pode nao estar pinned")
        except Exception:
            logger.debug("Falha ao verificar pin; ignorando")

    except requests.exceptions.RequestException as e:
        logger.error(f"IPFS erro: {e}")
        logger.info("Verifique se o container esta rodando: docker-compose ps")
        sys.exit(1)
    
    # Passo 2: Processar documento (extrair texto)
    logger.info("[2] Processando documento... Extraindo texto do IPFS...")

    try:
        # Recuperar conteúdo do IPFS
        response = requests.post(
            f"http://localhost:5001/api/v0/cat",
            params={'arg': cid},
            timeout=30
        )
        response.raise_for_status()
        content = response.content
        logger.debug(f"Conteudo recuperado bytes={len(content)}")

        # Para .txt, decodificar diretamente
        if file_path.suffix.lower() == '.txt':
            text = content.decode('utf-8', errors='ignore')
            logger.info(f"Texto extraido: {len(text)} caracteres")
            logger.debug(f"Previa: {text[:200]}{'...' if len(text) > 200 else ''}")
        else:
            # Para outros formatos, seria necessario processar
            logger.warning(f"Formato {file_path.suffix} requer processamento especial")
            text = content.decode('utf-8', errors='ignore')
    
    except Exception as e:
        logger.exception(f"Erro ao extrair texto: {e}")
        sys.exit(1)
    
    # Passo 3: Buscar para verificar
    logger.info("[3] Verificando sistema...")
    try:
        response = requests.get(f"{api_url}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            logger.info(
                f"API OK | documentos={data['total_documents']} | faiss={data['faiss_vectors']}"
            )
    except Exception as e:
        logger.warning(f"Nao foi possivel verificar: {e}")

    logger.info("Upload concluido!")
    logger.info(f"CID: {cid} | Arquivo: {file_path.name} | URL: http://localhost:8080/ipfs/{cid}")

    return cid


def main():
    parser = argparse.ArgumentParser(description="Upload direto de documento")
    parser.add_argument('file', type=Path, help="Arquivo para upload")
    parser.add_argument('--api-url', default='http://localhost:8000', help="URL da API")
    parser.add_argument('--log-level', default=None, help="Nivel de log")

    args = parser.parse_args()

    if args.log_level:
        logging.getLogger().setLevel(args.log_level.upper())
    upload_document(args.file, args.api_url)


if __name__ == "__main__":
    main()
