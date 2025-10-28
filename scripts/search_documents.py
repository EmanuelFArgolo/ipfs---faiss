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
from typing import List, Dict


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
    response = requests.post(
        f"{api_url}/search",
        json={"query": query, "top_k": top_k},
        timeout=30
    )
    response.raise_for_status()
    return response.json()


def print_results(data: Dict):
    """Imprime os resultados de forma formatada"""
    results = data.get('results', [])
    query = data.get('query', '')
    total = data.get('total_results', 0)
    
    print(f"\n🔍 Busca: '{query}'")
    print(f"📊 Total de resultados: {total}")
    print("=" * 80)
    
    if not results:
        print("\n❌ Nenhum resultado encontrado.")
        print("\n💡 Dicas:")
        print("   - Verifique se há documentos indexados: curl http://localhost:8000/health")
        print("   - Adicione documentos usando: python scripts/publish_document.py arquivo.pdf")
        return
    
    for i, result in enumerate(results, 1):
        print(f"\n📄 Resultado {i}")
        print(f"   Arquivo: {result['filename']}")
        print(f"   CID: {result['cid']}")
        print(f"   Score: {result['score']:.4f}")
        print(f"   Trecho:")
        
        # Formatar excerto
        excerpt = result['excerpt']
        max_length = 200
        if len(excerpt) > max_length:
            excerpt = excerpt[:max_length] + "..."
        
        # Quebrar em linhas de 70 caracteres
        words = excerpt.split()
        line = "      "
        for word in words:
            if len(line) + len(word) + 1 > 76:
                print(line)
                line = "      " + word
            else:
                line += " " + word if line != "      " else word
        if line.strip():
            print(line)
        
        print("-" * 80)


def check_health(api_url: str) -> Dict:
    """Verifica o status da API"""
    response = requests.get(f"{api_url}/health", timeout=5)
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
    
    args = parser.parse_args()
    
    try:
        # Verificar health se solicitado
        if args.show_health:
            print("🏥 Status do sistema:")
            health = check_health(args.api_url)
            print(f"   Status: {health['status']}")
            print(f"   IPFS conectado: {health['ipfs_connected']}")
            print(f"   Documentos: {health['total_documents']}")
            print(f"   Embeddings: {health['total_embeddings']}")
            print(f"   Vetores FAISS: {health['faiss_vectors']}")
        
        # Realizar busca
        print(f"\n🔎 Buscando por: '{args.query}'...")
        results = search_documents(args.query, args.api_url, args.top_k)
        
        # Imprimir resultados
        print_results(results)
        
    except requests.exceptions.ConnectionError:
        print(f"❌ Erro: Não foi possível conectar à API em {args.api_url}")
        print(f"\n💡 Verifique se o container está rodando:")
        print(f"   docker-compose ps")
        print(f"   docker-compose logs -f")
        sys.exit(1)
    except requests.exceptions.HTTPError as e:
        print(f"❌ Erro HTTP: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Erro: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
