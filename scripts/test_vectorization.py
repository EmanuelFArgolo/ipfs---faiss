#!/usr/bin/env python3
"""
Script de teste para verificar a vetorização TF-IDF

Uso:
    python test_vectorization.py
"""
import sys
sys.path.insert(0, './app')

from app.embeddings import EmbeddingGenerator
import numpy as np


def test_basic_vectorization():
    """Teste básico de vetorização"""
    print("=" * 60)
    print("TESTE 1: Vetorização Básica")
    print("=" * 60)
    
    # Criar vetorizador
    vectorizer = EmbeddingGenerator(max_features=100)
    
    # Textos de teste
    texts = [
        "Python is a programming language",
        "Machine learning with Python",
        "Docker containers are lightweight",
        "IPFS is a distributed file system"
    ]
    
    print(f"\nTextos de entrada ({len(texts)}):")
    for i, text in enumerate(texts, 1):
        print(f"  {i}. {text}")
    
    # Gerar embeddings
    embeddings = vectorizer.generate_embeddings(texts)
    
    print(f"\n✅ Embeddings gerados:")
    print(f"   Shape: {embeddings.shape}")
    print(f"   Dtype: {embeddings.dtype}")
    print(f"   Vocabulário: {vectorizer.get_dimension()} termos")
    
    # Verificar normalização
    norms = np.linalg.norm(embeddings, axis=1)
    print(f"\n   Normas L2: {norms}")
    print(f"   Normalizados: {np.allclose(norms, 1.0)}")


def test_similarity_search():
    """Teste de busca por similaridade"""
    print("\n" + "=" * 60)
    print("TESTE 2: Busca por Similaridade")
    print("=" * 60)
    
    vectorizer = EmbeddingGenerator(max_features=100)
    
    # Corpus
    documents = [
        "Docker is a containerization platform",
        "Python programming for data science",
        "IPFS peer-to-peer file sharing",
        "Machine learning algorithms in Python",
        "Container orchestration with Kubernetes"
    ]
    
    # Indexar documentos
    doc_embeddings = vectorizer.generate_embeddings(documents)
    
    # Query
    query = "Python machine learning"
    query_embedding = vectorizer.generate_embedding(query)
    
    # Calcular similaridade (cosine)
    similarities = np.dot(doc_embeddings, query_embedding)
    
    # Ordenar por similaridade
    ranked = sorted(enumerate(similarities), key=lambda x: x[1], reverse=True)
    
    print(f"\nQuery: '{query}'")
    print(f"\nResultados (top 3):")
    for rank, (idx, score) in enumerate(ranked[:3], 1):
        print(f"\n  {rank}. Score: {score:.4f}")
        print(f"     {documents[idx]}")
    
    # Verificar se o resultado faz sentido
    best_idx = ranked[0][0]
    best_doc = documents[best_idx]
    
    if "Python" in best_doc or "machine learning" in best_doc:
        print("\n✅ Busca funcionando corretamente!")
    else:
        print("\n⚠️  Resultado inesperado")


def test_empty_handling():
    """Teste de tratamento de textos vazios"""
    print("\n" + "=" * 60)
    print("TESTE 3: Tratamento de Textos Vazios")
    print("=" * 60)
    
    vectorizer = EmbeddingGenerator(max_features=50)
    
    texts = [
        "Normal text",
        "",
        "   ",
        "Another normal text"
    ]
    
    print(f"\nTextos (incluindo vazios):")
    for i, text in enumerate(texts, 1):
        print(f"  {i}. '{text}'")
    
    embeddings = vectorizer.generate_embeddings(texts)
    
    print(f"\n✅ Embeddings gerados: {embeddings.shape}")
    print(f"   Todos finitos: {np.all(np.isfinite(embeddings))}")
    
    # Verificar se textos vazios deram zero vector
    empty_norms = [np.linalg.norm(embeddings[i]) for i in [1, 2]]
    print(f"   Normas de textos vazios: {empty_norms}")


def test_vocabulary_persistence():
    """Teste de persistência do vocabulário"""
    print("\n" + "=" * 60)
    print("TESTE 4: Persistência de Vocabulário")
    print("=" * 60)
    
    import tempfile
    import os
    
    # Criar arquivo temporário
    with tempfile.NamedTemporaryFile(delete=False, suffix='.pkl') as f:
        temp_path = f.name
    
    try:
        # Primeiro vetorizador
        print("\n1. Criando vetorizador inicial...")
        vec1 = EmbeddingGenerator(max_features=50, vectorizer_path=temp_path)
        texts1 = ["Python programming", "Machine learning", "Data science"]
        embeddings1 = vec1.generate_embeddings(texts1)
        vocab_size_1 = vec1.get_dimension()
        
        print(f"   Vocabulário criado: {vocab_size_1} termos")
        print(f"   Salvo em: {temp_path}")
        
        # Segundo vetorizador (carrega do disco)
        print("\n2. Carregando vetorizador do disco...")
        vec2 = EmbeddingGenerator(max_features=50, vectorizer_path=temp_path)
        vocab_size_2 = vec2.get_dimension()
        
        print(f"   Vocabulário carregado: {vocab_size_2} termos")
        
        # Verificar consistência
        if vocab_size_1 == vocab_size_2:
            print("\n✅ Persistência funcionando!")
            
            # Testar que geram embeddings iguais
            test_text = "Python programming"
            emb1 = vec1.generate_embedding(test_text)
            emb2 = vec2.generate_embedding(test_text)
            
            if np.allclose(emb1, emb2):
                print("✅ Embeddings idênticos após reload!")
            else:
                print("⚠️  Embeddings diferentes")
        else:
            print("❌ Tamanhos de vocabulário diferentes!")
            
    finally:
        # Limpar arquivo temporário
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def test_performance():
    """Teste de performance"""
    print("\n" + "=" * 60)
    print("TESTE 5: Performance")
    print("=" * 60)
    
    import time
    
    vectorizer = EmbeddingGenerator(max_features=1000)
    
    # Gerar documentos de teste
    sample_text = "This is a sample document about machine learning and artificial intelligence. " * 10
    documents = [f"{sample_text} Document {i}" for i in range(100)]
    
    print(f"\nVetorizando {len(documents)} documentos...")
    
    start = time.time()
    embeddings = vectorizer.generate_embeddings(documents)
    elapsed = time.time() - start
    
    print(f"\n✅ Concluído em {elapsed:.3f}s")
    print(f"   {len(documents)/elapsed:.1f} docs/segundo")
    print(f"   {elapsed/len(documents)*1000:.2f}ms por documento")
    
    # Teste de busca
    query = "machine learning algorithms"
    
    start = time.time()
    query_emb = vectorizer.generate_embedding(query)
    similarities = np.dot(embeddings, query_emb)
    best_idx = np.argmax(similarities)
    elapsed = time.time() - start
    
    print(f"\n✅ Busca concluída em {elapsed*1000:.2f}ms")
    print(f"   Melhor match: documento {best_idx}")


def main():
    """Executar todos os testes"""
    print("\n" + "=" * 60)
    print("SUITE DE TESTES - TF-IDF VECTORIZATION")
    print("=" * 60)
    
    try:
        test_basic_vectorization()
        test_similarity_search()
        test_empty_handling()
        test_vocabulary_persistence()
        test_performance()
        
        print("\n" + "=" * 60)
        print("✅ TODOS OS TESTES CONCLUÍDOS COM SUCESSO!")
        print("=" * 60)
        print()
        
    except Exception as e:
        print(f"\n❌ ERRO: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
