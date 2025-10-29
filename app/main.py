import os
import json
from fastapi import FastAPI, HTTPException, UploadFile, File
from pydantic import BaseModel
from app.core import FAISSIndexer, FAISSSearcher
from typing import List
from app.ipfs_client import IPFSClient

# --- Configuração IPFS ---
IPFS_API_URL = os.getenv("IPFS_API_URL", "/ip4/127.0.0.1/tcp/5001")
try:
    ipfs = IPFSClient(IPFS_API_URL)
    if ipfs.check_connection():
        print(f"✅ (API) Conectado ao nó IPFS em {ipfs.base_url}")
    else:
        print(f"⚠️ (API) Falha ao verificar conexão IPFS em {ipfs.base_url}")
        ipfs = None
except Exception as e:
    print(f"⚠️ (API) Falha ao inicializar cliente IPFS: {e}")
    ipfs = None

# --- Configuração FAISS (do seu código) ---
DATA_DIR = os.getenv("DATA_DIR", "data")
INDEX_PATH = os.getenv("INDEX_PATH", "faiss.index")
META_PATH = os.getenv("META_PATH", "meta.pkl")

# Garante que os diretórios existam
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(os.path.dirname(INDEX_PATH), exist_ok=True)

# Caminho para o nosso novo mapa de CIDs
CID_MAP_PATH = os.path.join(os.path.dirname(INDEX_PATH), "cid_map.json")

app = FastAPI(title="Serviço Hub FAISS + IPFS")

searcher = None
if os.path.exists(INDEX_PATH) and os.path.exists(META_PATH):
    try:
        searcher = FAISSSearcher(INDEX_PATH, META_PATH)
        print("✅ (API) Pesquisador FAISS carregado.")
    except Exception as e:
        print(f"⚠️ (API) Índice corrompido: {e}")

class SearchRequest(BaseModel):
    query: str
    top_k: int = 3

class IndexRequest(BaseModel):
    cid: str
    filename: str

def get_cid_map():
    """Carrega o mapa de CIDs do disco."""
    if not os.path.exists(CID_MAP_PATH):
        return {}
    try:
        with open(CID_MAP_PATH, "r") as f:
            return json.load(f)
    except json.JSONDecodeError:
        return {}

def save_cid_map(cid_map):
    """Salva o mapa de CIDs no disco."""
    with open(CID_MAP_PATH, "w") as f:
        json.dump(cid_map, f, indent=2)

@app.post("/index")
def index_documents():
    """(Re)indexa manualmente TUDO o que está na pasta DATA_DIR."""
    global searcher
    try:
        print("(API) Reindexação manual iniciada...")
        indexer = FAISSIndexer(DATA_DIR, INDEX_PATH, META_PATH)
        indexer.index()
        searcher = FAISSSearcher(INDEX_PATH, META_PATH)
        print("✅ (API) Reindexação manual concluída.")
        return {"status": "success", "message": "Documentos indexados."}
    except Exception as e:
        import traceback
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/index-cid")
def index_cid(request: IndexRequest):
    """
    [NOVA ROTA] Baixa um arquivo via CID e o indexa.
    Esta rota é chamada pelo 'index_worker.py'.
    """
    global searcher
    if ipfs is None:
        raise HTTPException(503, "Serviço IPFS não conectado")

    print(f"(API) Indexando por CID: {request.filename} ({request.cid})")
    target_path = os.path.join(DATA_DIR, request.filename)

    if os.path.exists(target_path):
        print(f"(API) Arquivo {request.filename} já existe. Reindexando...")
        # (Opcional: verificar hash se quiser ter certeza que é o mesmo)

    try:
        # 1. Baixar o conteúdo do IPFS
        print(f"(API) Baixando {request.filename} do IPFS...")
        content_bytes = ipfs.cat(request.cid)
        with open(target_path, "wb") as f:
            f.write(content_bytes)

        # 2. Atualizar o mapa de CIDs
        cid_map = get_cid_map()
        cid_map[request.filename] = request.cid
        save_cid_map(cid_map)

        # 3. Chamar o FAISSIndexer (reindexa tudo)
        # (Uma otimização futura seria adicionar ao índice sem refazer tudo)
        indexer = FAISSIndexer(DATA_DIR, INDEX_PATH, META_PATH)
        indexer.index()
        searcher = FAISSSearcher(INDEX_PATH, META_PATH)

        return {"status": "success", "message": f"{request.filename} baixado e indexado."}

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/search")
def search(request: SearchRequest):
    """
    [MODIFICADO] Busca no FAISS e retorna os resultados com o CID.
    """
    if searcher is None:
        raise HTTPException(status_code=400, detail="Índice não criado. POST /index primeiro.")

    results = searcher.search(request.query, request.top_k)

    # Carrega o mapa de CIDs para enriquecer os resultados
    cid_map = get_cid_map()

    final_results = []
    for res in results:
        filename = res.get("source") # "source" é o filename
        cid = cid_map.get(filename)  # Pega o CID do nosso mapa
        res["cid"] = cid             # Adiciona o CID no JSON de resposta
        final_results.append(res)

    return {"results": final_results}

@app.get("/health")
def health():
    return {"status": "ok", "indexed": searcher is not None}

@app.post("/upload")
async def upload_files(files: List[UploadFile] = File(...)):
    """
    [MODIFICADO] Rota de upload manual do Admin (no Hub).
    Agora também adiciona ao IPFS e atualiza o mapa de CIDs.
    """
    global searcher
    if ipfs is None:
        raise HTTPException(503, "Serviço IPFS não conectado")

    supported_extensions = {".txt", ".md", ".pdf", ".docx"}
    uploaded_files = []
    rejected_files = []
    cid_map = get_cid_map()

    try:
        for file in files:
            file_ext = os.path.splitext(file.filename)[1].lower()
            if file_ext not in supported_extensions:
                rejected_files.append({"filename": file.filename, "reason": "Extensão não suportada"})
                continue

            # 1. Salvar ficheiro no DATA_DIR
            file_path = os.path.join(DATA_DIR, file.filename)
            content = await file.read()
            with open(file_path, "wb") as f:
                f.write(content)

            # 2. Adicionar ao IPFS local
            res = ipfs.add(file_path)
            cid = res['Hash']

            # 3. Atualizar mapa de CIDs
            cid_map[file.filename] = cid
            uploaded_files.append({"filename": file.filename, "cid": cid})

        save_cid_map(cid_map)

        if not uploaded_files:
            raise HTTPException(status_code=400, detail="Nenhum ficheiro válido.")

        # 4. Reindexar (FAISS)
        print(f"🔄 Reindexando após upload manual...")
        indexer = FAISSIndexer(DATA_DIR, INDEX_PATH, META_PATH)
        indexer.index()
        searcher = FAISSSearcher(INDEX_PATH, META_PATH)

        return {
            "status": "success",
            "message": "Ficheiro(s) carregado(s), adicionado(s) ao IPFS e indexado(s).",
            "uploaded": uploaded_files,
            "rejected": rejected_files if rejected_files else None
        }

    except Exception as e:
        import traceback
        print(traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/files")
def list_files():
    """Lista os ficheiros na pasta data/ (seu código original)."""
    if not os.path.exists(DATA_DIR):
        return {"files": [], "count": 0}

    files = []
    for file_path in os.listdir(DATA_DIR):
        full_path = os.path.join(DATA_DIR, file_path)
        if os.path.isfile(full_path):
            file_size = os.path.getsize(full_path)
            files.append({
                "filename": file_path,
                "size_bytes": file_size,
                "size_kb": round(file_size / 1024, 2)
            })

    return {"files": files, "count": len(files)}