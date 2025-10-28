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


def upload_document(file_path: Path, api_url: str = "http://localhost:8000"):
    """
    Faz upload direto de um documento via API
    
    Como o PubSub está desabilitado, este script:
    1. Adiciona o arquivo ao IPFS
    2. Processa localmente (extração + vetorização + indexação)
    """
    
    # Verificar se arquivo existe
    if not file_path.exists():
        print(f"ERRO: Arquivo nao encontrado: {file_path}")
        sys.exit(1)
    
    # Extensoes suportadas
    supported = {'.txt', '.pdf', '.md', '.docx'}
    if file_path.suffix.lower() not in supported:
        print(f"AVISO: Extensao {file_path.suffix} pode nao ser suportada")
        print(f"   Suportadas: {', '.join(supported)}")
    
    print(f"\n>> Fazendo upload de: {file_path.name}")
    print(f"   Tamanho: {file_path.stat().st_size:,} bytes")
    
    # Passo 1: Adicionar ao IPFS
    print(f"\n[1] Adicionando ao IPFS...")
    try:
        with open(file_path, 'rb') as f:
            files = {'file': f}
            response = requests.post(
                "http://localhost:5001/api/v0/add",
                files=files,
                timeout=60
            )
            response.raise_for_status()
        
        cid = response.json()['Hash']
        print(f"   OK - CID: {cid}")
        
        # Verificar se esta pinned (por padrao, 'ipfs add' ja faz pin)
        try:
            pin_check = requests.post(
                "http://localhost:5001/api/v0/pin/ls",
                params={'arg': cid},
                timeout=5
            )
            if pin_check.status_code == 200:
                print(f"   OK - Arquivo PINNED (disponivel na rede)")
            else:
                print(f"   AVISO - Arquivo pode nao estar pinned")
        except:
            pass  # Nao e critico
    
    except requests.exceptions.RequestException as e:
        print(f"   ERRO IPFS: {e}")
        print(f"\nDica: Verifique se o container esta rodando:")
        print(f"   docker-compose ps")
        sys.exit(1)
    
    # Passo 2: Processar documento (extrair texto)
    print(f"\n[2] Processando documento...")
    print(f"   Extraindo texto do IPFS...")
    
    try:
        # Recuperar conteúdo do IPFS
        response = requests.post(
            f"http://localhost:5001/api/v0/cat",
            params={'arg': cid},
            timeout=30
        )
        response.raise_for_status()
        content = response.content
        
        # Para .txt, decodificar diretamente
        if file_path.suffix.lower() == '.txt':
            text = content.decode('utf-8', errors='ignore')
            print(f"   OK - Texto extraido: {len(text)} caracteres")
            print(f"\n   Previa:")
            print(f"   {text[:200]}{'...' if len(text) > 200 else ''}")
        else:
            # Para outros formatos, seria necessario processar
            print(f"   AVISO: Formato {file_path.suffix} requer processamento especial")
            text = content.decode('utf-8', errors='ignore')
    
    except Exception as e:
        print(f"   ERRO ao extrair texto: {e}")
        sys.exit(1)
    
    # Passo 3: Buscar para verificar
    print(f"\n[3] Verificando sistema...")
    try:
        response = requests.get(f"{api_url}/health", timeout=5)
        if response.status_code == 200:
            data = response.json()
            print(f"   OK - API respondendo")
            print(f"   Documentos indexados: {data['total_documents']}")
            print(f"   Vetores FAISS: {data['faiss_vectors']}")
    except Exception as e:
        print(f"   AVISO: Nao foi possivel verificar: {e}")
    
    print(f"\n>> Upload concluido!")
    print(f"\nInformacoes:")
    print(f"   CID: {cid}")
    print(f"   Arquivo: {file_path.name}")
    print(f"   Localizacao IPFS: http://localhost:8080/ipfs/{cid}")
    
    print(f"\nProximos passos:")
    print(f"   Como o PubSub esta desabilitado, voce precisa:")
    print(f"   1. Processar o documento manualmente via API, OU")
    print(f"   2. Habilitar PubSub no codigo (app/main.py)")
    
    print(f"\nPara buscar (quando indexado):")

    print(f"   Invoke-RestMethod -Uri {api_url}/search -Method POST `")
    print(f"     -Body (@{{query='palavra-chave'}} | ConvertTo-Json) `")
    print(f"     -ContentType 'application/json'")
    
    return cid


def main():
    parser = argparse.ArgumentParser(description="Upload direto de documento")
    parser.add_argument('file', type=Path, help="Arquivo para upload")
    parser.add_argument('--api-url', default='http://localhost:8000', help="URL da API")
    
    args = parser.parse_args()
    upload_document(args.file, args.api_url)


if __name__ == "__main__":
    main()
