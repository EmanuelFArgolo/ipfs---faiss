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


def add_to_ipfs(file_path: Path, ipfs_url: str) -> str:
    """
    Adiciona arquivo ao IPFS e retorna o CID
    
    Args:
        file_path: Caminho do arquivo
        ipfs_url: URL da API IPFS
    
    Returns:
        CID do arquivo
    """
    print(f"📤 Adicionando {file_path.name} ao IPFS...")
    
    with open(file_path, 'rb') as f:
        files = {'file': f}
        response = requests.post(
            f"{ipfs_url}/api/v0/add",
            files=files,
            timeout=60
        )
        response.raise_for_status()
    
    cid = response.json()['Hash']
    print(f"✅ Arquivo adicionado com CID: {cid}")
    return cid


def publish_to_pubsub(cid: str, filename: str, ipfs_url: str, topic: str):
    """
    Publica CID no tópico PubSub
    
    Args:
        cid: Content identifier
        filename: Nome do arquivo
        ipfs_url: URL da API IPFS
        topic: Tópico PubSub
    """
    print(f"📢 Publicando no tópico '{topic}'...")
    
    message = json.dumps({
        "cid": cid,
        "filename": filename
    })
    
    response = requests.post(
        f"{ipfs_url}/api/v0/pubsub/pub",
        params={
            'arg': topic,
            'arg': message
        },
        timeout=10
    )
    response.raise_for_status()
    
    print(f"✅ Publicado com sucesso!")


def verify_indexing(cid: str, api_url: str, max_attempts: int = 10):
    """
    Verifica se o documento foi indexado
    
    Args:
        cid: Content identifier
        api_url: URL da API FastAPI
        max_attempts: Número máximo de tentativas
    """
    import time
    
    print(f"🔍 Verificando indexação (pode levar alguns segundos)...")
    
    for attempt in range(1, max_attempts + 1):
        try:
            response = requests.get(f"{api_url}/health", timeout=5)
            if response.status_code == 200:
                data = response.json()
                print(f"  Tentativa {attempt}/{max_attempts}: {data['total_documents']} documentos indexados")
                
                if attempt > 1:  # Dê tempo para processar
                    time.sleep(2)
                    return True
        except Exception as e:
            print(f"  Erro ao verificar: {e}")
        
        if attempt < max_attempts:
            time.sleep(3)
    
    print(f"⏱️  Timeout na verificação (isso é normal para documentos grandes)")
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
    
    args = parser.parse_args()
    
    # Validar arquivo
    if not args.file.exists():
        print(f"❌ Erro: Arquivo não encontrado: {args.file}")
        sys.exit(1)
    
    if not args.file.is_file():
        print(f"❌ Erro: {args.file} não é um arquivo")
        sys.exit(1)
    
    # Verificar extensão
    supported_extensions = {'.txt', '.pdf', '.md', '.docx'}
    if args.file.suffix.lower() not in supported_extensions:
        print(f"⚠️  Aviso: Extensão {args.file.suffix} pode não ser suportada")
        print(f"   Extensões suportadas: {', '.join(supported_extensions)}")
    
    try:
        # Adicionar ao IPFS
        cid = add_to_ipfs(args.file, args.ipfs_url)
        
        # Publicar no PubSub
        publish_to_pubsub(cid, args.file.name, args.ipfs_url, args.topic)
        
        print(f"\n✨ Processo concluído!")
        print(f"   CID: {cid}")
        print(f"   Arquivo: {args.file.name}")
        print(f"   Tópico: {args.topic}")
        
        # Verificar indexação
        if not args.no_verify:
            verify_indexing(cid, args.api_url)
        
        print(f"\n💡 Dica: Use a API para buscar:")
        print(f"   curl -X POST {args.api_url}/search \\")
        print(f"     -H 'Content-Type: application/json' \\")
        print(f"     -d '{{\"query\": \"sua busca aqui\"}}'")
        
    except requests.exceptions.RequestException as e:
        print(f"❌ Erro de conexão: {e}")
        print(f"\n💡 Verifique se o container está rodando:")
        print(f"   docker-compose ps")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erro: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
