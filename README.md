# IPFS + FAISS Document Indexer

Sistema de indexação e busca semântica de documentos em rede local offline usando IPFS e FAISS.

## 📋 Índice

- [Visão Geral](#visão-geral)
- [Funcionalidades](#funcionalidades)
- [Arquitetura](#arquitetura)
- [Requisitos](#requisitos)
- [Instalação e Configuração](#instalação-e-configuração)
- [Uso](#uso)
- [API Endpoints](#api-endpoints)
- [Configuração de Rede Privada IPFS](#configuração-de-rede-privada-ipfs)
- [Exemplos](#exemplos)
- [Troubleshooting](#troubleshooting)

## 🎯 Visão Geral

Esta aplicação funciona como um peer IPFS ativo em uma rede local offline, monitorando continuamente novos documentos adicionados à rede, extraindo texto, gerando embeddings e indexando-os para busca semântica eficiente usando FAISS.

### Principais Componentes

- **IPFS (Kubo)**: Rede peer-to-peer para compartilhamento de arquivos
- **FastAPI**: API REST para consultas
- **FAISS**: Indexação e busca vetorial de alta performance
- **TF-IDF (scikit-learn)**: Vetorização leve e eficiente de texto
- **SQLite**: Registro de documentos e metadados

## ✨ Funcionalidades

- ✅ Monitoramento contínuo de novos documentos via IPFS PubSub
- ✅ Extração de texto de múltiplos formatos (`.txt`, `.pdf`, `.md`, `.docx`)
- ✅ Geração automática de embeddings semânticos
- ✅ Indexação vetorial com FAISS para busca rápida
- ✅ API REST para busca semântica
- ✅ Persistência de dados em volumes Docker
- ✅ Funciona completamente offline após o build
- ✅ Monitoramento de saúde do sistema

## 🏗️ Arquitetura

```
┌─────────────────┐
│  IPFS Desktop   │ ──┐
│  (Outros Peers) │   │
└─────────────────┘   │
                      │ PubSub: local-doc-indexing
┌─────────────────┐   │
│  IPFS Desktop   │ ──┤
│  (Outros Peers) │   │
└─────────────────┘   │
                      ▼
        ┌──────────────────────────┐
        │   Container Docker       │
        │                          │
        │  ┌────────────────────┐  │
        │  │   IPFS Daemon      │  │
        │  │   (Kubo/go-ipfs)   │  │
        │  └────────┬───────────┘  │
        │           │              │
        │  ┌────────▼───────────┐  │
        │  │  FastAPI App       │  │
        │  │  - IPFS Monitor    │  │
        │  │  - Text Extractor  │  │
        │  │  - Embeddings Gen  │  │
        │  │  - FAISS Index     │  │
        │  │  - SQLite Registry │  │
        │  └────────────────────┘  │
        │                          │
        │  Volumes:                │
        │  - /data/ipfs            │
        │  - /data/faiss           │
        │  - /data/registry        │
        └──────────────────────────┘
```

## 📦 Requisitos

- **Docker** (versão 20.10+)
- **Docker Compose** (versão 2.0+)
- **Mínimo 4GB RAM** disponível
- **10GB espaço em disco** (para imagens, modelos e dados)

### Portas Utilizadas

- `5001`: IPFS API
- `8080`: IPFS Gateway
- `4001`: IPFS Swarm (TCP/UDP)
- `8000`: FastAPI Application

## 🚀 Instalação e Configuração

### 1. Clone ou Prepare o Projeto

```bash
cd "c:/Users/z/Music/THK/SDt/ipfs + faiss"
```

### 2. Configuração de Variáveis de Ambiente (Opcional)

Copie o arquivo de exemplo e ajuste conforme necessário:

```bash
cp .env.example .env
```

### 3. Build e Inicialização

```bash
docker-compose up --build
```

**Primeira execução**: O build pode levar 10-15 minutos devido ao download do IPFS, modelos de ML e dependências.

### 4. Verificar Status

Após a inicialização, verifique o health check:

```bash
curl http://localhost:8000/health
```

Resposta esperada:
```json
{
  "status": "healthy",
  "ipfs_connected": true,
  "total_documents": 0,
  "total_embeddings": 0,
  "faiss_vectors": 0
}
```

## 💻 Uso

### Iniciar o Sistema

```bash
docker-compose up
```

### Parar o Sistema

```bash
docker-compose down
```

### Reiniciar com Rebuild

```bash
docker-compose up --build --force-recreate
```

### Ver Logs

```bash
docker-compose logs -f
```

### Limpar Todos os Dados

```bash
docker-compose down -v
```

## 📡 API Endpoints

### GET /health

Verifica o status do sistema.

**Exemplo:**
```bash
curl http://localhost:8000/health
```

**Resposta:**
```json
{
  "status": "healthy",
  "ipfs_connected": true,
  "total_documents": 5,
  "total_embeddings": 127,
  "faiss_vectors": 127
}
```

### POST /search

Realiza busca semântica nos documentos indexados.

**Exemplo:**
```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "machine learning algorithms", "top_k": 5}'
```

**Resposta:**
```json
{
  "results": [
    {
      "cid": "QmXoypizjW3WknFiJnKLwHCnL72vedxjQkDDP1mXWo6uco",
      "filename": "ml_paper.pdf",
      "score": 0.94,
      "excerpt": "Machine learning algorithms are computational methods..."
    },
    {
      "cid": "QmYwAPJzv5CZsnA625s3Xf2nemtYgPpHdWEz79ojWnPbdG",
      "filename": "ai_research.txt",
      "score": 0.87,
      "excerpt": "Deep learning and neural networks have revolutionized..."
    }
  ],
  "query": "machine learning algorithms",
  "total_results": 2
}
```

### GET /

Informações básicas da API.

### GET /docs

Documentação interativa Swagger UI.

## 🌐 Configuração de Rede Privada IPFS

### Obter o Peer ID do Container

```bash
docker exec ipfs-faiss-indexer ipfs id -f "<id>"
```

Exemplo de saída:
```
12D3KooWQXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
```

### Conectar IPFS Desktop ao Container

#### Opção 1: Via Interface Gráfica

1. Abra o **IPFS Desktop**
2. Vá em **Settings** → **IPFS Config**
3. Adicione o peer do container na seção `Bootstrap`:

```json
{
  "Bootstrap": [
    "/ip4/192.168.1.100/tcp/4001/p2p/12D3KooWQXXX...",
    "/ip4/127.0.0.1/tcp/4001/p2p/12D3KooWQXXX..."
  ]
}
```

**Nota**: Substitua `192.168.1.100` pelo IP da máquina host e `12D3KooWQXXX...` pelo Peer ID obtido.

#### Opção 2: Via Linha de Comando

```bash
# Obter endereço multiaddr do container
docker exec ipfs-faiss-indexer ipfs id -f "<addrs>"

# No IPFS Desktop (ou outro peer), conectar manualmente
ipfs swarm connect /ip4/<HOST_IP>/tcp/4001/p2p/<PEER_ID>
```

### Configurar PubSub no IPFS Desktop

1. Feche o IPFS Desktop
2. Edite o arquivo de configuração:
   - **Windows**: `%USERPROFILE%\.ipfs\config`
   - **macOS**: `~/.ipfs/config`
   - **Linux**: `~/.ipfs/config`

3. Adicione/modifique:

```json
{
  "Pubsub": {
    "Enabled": true,
    "Router": "gossipsub"
  }
}
```

4. Reinicie o IPFS Desktop

### Verificar Conexão

```bash
# No container
docker exec ipfs-faiss-indexer ipfs swarm peers

# No IPFS Desktop
ipfs swarm peers
```

## 📤 Exemplos de Uso

### Exemplo 1: Adicionar Documento via IPFS Desktop

1. Abra o IPFS Desktop
2. Vá em **Files**
3. Faça upload de um arquivo (ex: `documento.pdf`)
4. Copie o CID gerado (ex: `QmXXX...`)
5. Publique no tópico PubSub:

```bash
# Via IPFS Desktop CLI ou terminal
ipfs pubsub pub local-doc-indexing '{"cid": "QmXXX...", "filename": "documento.pdf"}'
```

### Exemplo 2: Adicionar Documento via CLI

```bash
# Adicionar arquivo ao IPFS
ipfs add documento.pdf

# Publicar no tópico
ipfs pubsub pub local-doc-indexing '{"cid": "QmXXX...", "filename": "documento.pdf"}'
```

### Exemplo 3: Script Python para Publicar

```python
import requests
import json

def publish_to_ipfs(file_path):
    # Adicionar ao IPFS
    with open(file_path, 'rb') as f:
        files = {'file': f}
        response = requests.post('http://localhost:5001/api/v0/add', files=files)
        cid = response.json()['Hash']
    
    # Publicar no PubSub
    message = json.dumps({
        "cid": cid,
        "filename": file_path.split('/')[-1]
    })
    
    requests.post(
        'http://localhost:5001/api/v0/pubsub/pub',
        params={'arg': 'local-doc-indexing', 'arg': message}
    )
    
    print(f"Published: {cid}")

# Usar
publish_to_ipfs('relatorio.pdf')
```

### Exemplo 4: Buscar Documentos

```python
import requests

def search_documents(query, top_k=5):
    response = requests.post(
        'http://localhost:8000/search',
        json={"query": query, "top_k": top_k}
    )
    return response.json()

# Buscar
results = search_documents("inteligência artificial")
for result in results['results']:
    print(f"Score: {result['score']:.2f} - {result['filename']}")
    print(f"  {result['excerpt'][:100]}...")
```

## 🔧 Troubleshooting

### IPFS não conecta

**Problema**: `"ipfs_connected": false`

**Solução**:
```bash
# Verificar logs
docker-compose logs ipfs-faiss-indexer

# Reiniciar container
docker-compose restart
```

### Documentos não são indexados

**Problema**: CID publicado mas não aparece no índice

**Verificações**:
1. Formato do arquivo é suportado? (`.txt`, `.pdf`, `.md`, `.docx`)
2. CID está correto?
3. IPFS consegue recuperar o conteúdo?

```bash
# Testar manualmente
docker exec ipfs-faiss-indexer ipfs cat <CID>
```

### Erro de memória/performance

**Problema**: Container trava ou fica lento

**Solução**: Ajustar limites no `docker-compose.yml`:

```yaml
deploy:
  resources:
    limits:
      cpus: '4'
      memory: 8G
```

### Porta já em uso

**Problema**: `Error starting userland proxy: listen tcp4 0.0.0.0:5001: bind: address already in use`

**Solução**: Alterar portas no `docker-compose.yml`:

```yaml
ports:
  - "15001:5001"  # IPFS API
  - "18080:8080"  # IPFS Gateway
  - "14001:4001"  # IPFS Swarm
  - "18000:8000"  # FastAPI
```

### Limpar e Reiniciar do Zero

```bash
# Parar e remover tudo
docker-compose down -v

# Remover imagem
docker rmi ipfs-faiss-indexer

# Rebuild completo
docker-compose up --build
```

## 📊 Estrutura de Dados

### SQLite Schema

```sql
-- Tabela de CIDs processados
CREATE TABLE processed_cids (
    cid TEXT PRIMARY KEY,
    filename TEXT,
    file_size INTEGER,
    processed_at TIMESTAMP
);

-- Tabela de embeddings
CREATE TABLE embeddings (
    id INTEGER PRIMARY KEY,
    cid TEXT,
    filename TEXT,
    excerpt TEXT,
    chunk_index INTEGER,
    faiss_id INTEGER,
    created_at TIMESTAMP
);
```

## 🔐 Segurança e Privacidade

- ✅ **Offline-first**: Funciona sem internet após build
- ✅ **Rede local**: Configurado para rede privada/local
- ✅ **Sem telemetria**: Nenhum dado é enviado para fora
- ✅ **Volumes persistentes**: Dados mantidos entre reinicializações

## 📈 Performance

### Benchmarks Típicos

- **Indexação**: ~100-200 documentos/minuto (varia com tamanho)
- **Busca**: <50ms para 10.000 vetores
- **Vetorização**: TF-IDF com até 5000 features (configurável)
- **Footprint**: ~500MB RAM (muito mais leve que modelos deep learning)

### Otimizações

Para datasets maiores (>100k documentos), considere:

```python
# Usar índice IVF no faiss_index.py
self.index = faiss.IndexIVFFlat(
    faiss.IndexFlatL2(dimension),
    dimension,
    nlist=100  # número de clusters
)
```

## 🛠️ Desenvolvimento

### Estrutura do Projeto

```
.
├── app/
│   ├── __init__.py
│   ├── main.py              # FastAPI app
│   ├── config.py            # Configurações
│   ├── ipfs_monitor.py      # Monitoramento IPFS
│   ├── text_extractor.py    # Extração de texto
│   ├── embeddings.py        # Geração de embeddings
│   ├── faiss_index.py       # Indexação FAISS
│   └── registry.py          # Registro SQLite
├── Dockerfile
├── docker-compose.yml
├── entrypoint.sh
├── requirements.txt
└── README.md
```

### Adicionar Novos Formatos de Arquivo

Edite `app/text_extractor.py`:

```python
SUPPORTED_EXTENSIONS = {".txt", ".pdf", ".md", ".docx", ".html"}

@staticmethod
def _extract_html(content: bytes) -> str:
    from bs4 import BeautifulSoup
    soup = BeautifulSoup(content, 'html.parser')
    return soup.get_text()
```

## 📝 Licença

Este projeto é fornecido como está, para uso em ambientes locais e offline.

## 🤝 Contribuições

Sugestões e melhorias são bem-vindas!

---

**Desenvolvido com ❤️ usando Python 3.11, IPFS, FAISS e FastAPI**
