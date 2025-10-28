#!/usr/bin/env python3
"""
Indexa um documento do IPFS manualmente (sem PubSub)

Uso:
    python scripts/index_document.py QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB teste.txt
"""
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import argparse
import requests
from pathlib import Path

# Importar modulos da aplicacao
from app.config import config
from app.registry import Registry
from app.text_extractor import TextExtractor, chunk_text
from app.embeddings import EmbeddingGenerator
from app.faiss_index import FAISSIndex


def index_document(cid: str, filename: str):
    """
    Indexa um documento do IPFS
    
    Args:
        cid: Content ID do IPFS
        filename: Nome do arquivo original
    """
    print(f"\n=== Indexando Documento ===")
    print(f"CID: {cid}")
    print(f"Arquivo: {filename}")
    
    # Inicializar componentes
    print(f"\n[1] Inicializando componentes...")
    registry = Registry(config.registry_db_path)
    print(f"   OK - Registry")
    
    embedding_generator = EmbeddingGenerator(
        max_features=config.vectorizer_max_features,
        vectorizer_path=config.vectorizer_path
    )
    print(f"   OK - TF-IDF Vectorizer")
    
    faiss_index = FAISSIndex(
        config.faiss_index_path,
        embedding_generator.get_dimension()
    )
    print(f"   OK - FAISS Index")
    
    text_extractor = TextExtractor()
    print(f"   OK - Text Extractor")
    
    # Verificar se ja foi processado
    if registry.is_cid_processed(cid):
        print(f"\n! Documento ja foi processado anteriormente")
        response = input("Deseja reprocessar? (s/N): ")
        if response.lower() != 's':
            print("Operacao cancelada")
            return
    
    # Recuperar conteudo do IPFS
    print(f"\n[2] Recuperando conteudo do IPFS...")
    try:
        response = requests.post(
            f"{config.ipfs_api_url}/api/v0/cat",
            params={'arg': cid},
            timeout=30
        )
        response.raise_for_status()
        content = response.content
        print(f"   OK - {len(content)} bytes recuperados")
    except Exception as e:
        print(f"   ERRO: {e}")
        sys.exit(1)
    
    # Extrair texto
    print(f"\n[3] Extraindo texto...")
    try:
        text = text_extractor.extract_text(content, filename)
        print(f"   OK - {len(text)} caracteres extraidos")
        print(f"\n   Previa:")
        print(f"   {text[:200]}{'...' if len(text) > 200 else ''}")
    except Exception as e:
        print(f"   ERRO: {e}")
        sys.exit(1)
    
    if not text.strip():
        print(f"\n! Nenhum texto extraido. Abortando.")
        sys.exit(1)
    
    # Dividir em chunks
    print(f"\n[4] Dividindo em chunks...")
    chunks = chunk_text(text, config.chunk_size)
    print(f"   OK - {len(chunks)} chunks criados")
    
    # Gerar embeddings
    print(f"\n[5] Gerando embeddings (TF-IDF)...")
    try:
        embeddings = embedding_generator.generate_embeddings(chunks)
        print(f"   OK - {embeddings.shape[0]} embeddings gerados")
        print(f"   Dimensao: {embeddings.shape[1]}")
    except Exception as e:
        print(f"   ERRO: {e}")
        sys.exit(1)
    
    # Adicionar ao FAISS
    print(f"\n[6] Indexando no FAISS...")
    try:
        ids = faiss_index.add_embeddings(embeddings)
        start_id = ids[0] if ids else 0
        print(f"   OK - Vetores adicionados (IDs: {ids[0]} a {ids[-1]})")
    except Exception as e:
        print(f"   ERRO: {e}")
        sys.exit(1)
    
    # Registrar no banco
    print(f"\n[7] Registrando no banco de dados...")
    try:
        # Marcar CID como processado
        registry.mark_cid_processed(cid, filename, len(content))
        print(f"   OK - CID marcado como processado")
        
        # Adicionar embeddings
        for i, chunk in enumerate(chunks):
            faiss_id = ids[i]
            registry.add_embedding(
                cid=cid,
                filename=filename,
                excerpt=chunk,
                chunk_index=i,
                faiss_id=faiss_id
            )
        
        print(f"   OK - {len(chunks)} chunks registrados")
    except Exception as e:
        print(f"   ERRO: {e}")
        sys.exit(1)
    
    # Verificar resultado
    print(f"\n=== Indexacao Concluida ===")
    print(f"Documento: {filename}")
    print(f"CID: {cid}")
    print(f"Chunks: {len(chunks)}")
    print(f"Vetores FAISS: {faiss_index.get_total_vectors()}")
    
    # Testar busca
    print(f"\n[Teste] Fazendo busca de teste...")
    test_query = chunks[0][:50]  # Primeira parte do primeiro chunk
    print(f"Query: '{test_query}'")
    
    query_embedding = embedding_generator.generate_embedding(test_query)
    results = faiss_index.search(query_embedding, k=3)
    
    print(f"\nResultados:")
    for i, (idx, score) in enumerate(results, 1):
        chunk_data = registry.get_embedding_by_faiss_id(idx)
        if chunk_data:
            print(f"  {i}. Score: {score:.4f} - '{chunk_data['excerpt'][:80]}...'")
    
    print(f"\n>> Documento indexado com sucesso!")
    print(f"\nAgora voce pode pesquisar usando:")
    print(f"  Invoke-RestMethod -Uri http://localhost:8000/search -Method POST `")
    print(f"    -Body (@{{query='teste'}} | ConvertTo-Json) `")
    print(f"    -ContentType 'application/json'")


def main():
    parser = argparse.ArgumentParser(description="Indexa documento do IPFS manualmente")
    parser.add_argument('cid', help="Content ID (CID) do IPFS")
    parser.add_argument('filename', help="Nome do arquivo original")
    
    args = parser.parse_args()
    
    try:
        index_document(args.cid, args.filename)
    except KeyboardInterrupt:
        print(f"\n\nOperacao cancelada pelo usuario")
        sys.exit(1)
    except Exception as e:
        print(f"\nERRO: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
