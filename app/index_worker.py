import os
import requests
import time
import sys

# Robust import: prefer package import, fallback by adding project root to sys.path then importing package
try:
    from app.ipfs_client import IPFSClient  # type: ignore
except ModuleNotFoundError:
    project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    if project_root not in sys.path:
        sys.path.insert(0, project_root)
    from app.ipfs_client import IPFSClient  # type: ignore

# Endereços (via variáveis de ambiente do docker-compose)
IPFS_API_URL = os.getenv("IPFS_API_URL", "/ip4/127.0.0.1/tcp/5001")
API_HOST = os.getenv("API_HOST", "http://localhost:8000")

# O tópico PubSub que todos os clientes usarão para publicar
TOPIC = "quiz-doc-submissions"


def wait_for_api(api_url):
    """Espera a API FastAPI ficar online antes de começar."""
    print(f"(Worker) Aguardando a API em {api_url} ficar pronta...")
    while True:
        try:
            r = requests.get(api_url)
            if r.status_code == 200:
                print("✅ (Worker) API Pronta.")
                return
        except requests.ConnectionError:
            pass
        time.sleep(3)


def main_loop():
    print("🚀 (Worker) Iniciado...")

    # Espera a API e o IPFS
    wait_for_api(f"{API_HOST}/health")

    try:
        ipfs = IPFSClient(IPFS_API_URL)
        if not ipfs.check_connection():
            raise RuntimeError("IPFS não acessível")
        print(f"✅ (Worker) Conectado ao IPFS em {ipfs.base_url}")
        print(f"🎧 (Worker) Ouvindo o tópico PubSub: {TOPIC}")
    except Exception as e:
        print(f"❌ (Worker) Falha ao conectar ao IPFS. Saindo. Erro: {e}")
        sys.exit(1)

    # Loop de reconexão resiliente ao PubSub
    backoff = 5
    while True:
        try:
            for message in ipfs.pubsub_subscribe(TOPIC):
                try:
                    # O 'data' vem como bytes, decodificar
                    data = message['data'].decode('utf-8')

                    # Nosso formato de mensagem é: "cid|filename"
                    cid, filename = data.split('|')

                    print(f"\n📩 (Worker) Mensagem PubSub recebida:")
                    print(f"   Arquivo: {filename}")
                    print(f"   CID: {cid}")

                    # Avisa a API FastAPI para baixar e indexar este arquivo
                    print(f"(Worker) Solicitando à API para indexar...")
                    r = requests.post(
                        f"{API_HOST}/index-cid",
                        json={"cid": cid, "filename": filename}
                    )

                    if r.status_code == 200:
                        print("✅ (Worker) API indexou o arquivo com sucesso.")
                    else:
                        print(f"⚠️ (Worker) API falhou ao indexar: {r.status_code} - {r.text}")

                except Exception as e:
                    print(f"❌ (Worker) Erro ao processar mensagem PubSub: {e}")
                    # (Continua o loop para a próxima mensagem)
            # Se o iterador terminar, recomeça
            print(f"(Worker) Fluxo de PubSub finalizado. Reassinando em {backoff}s...")
            time.sleep(backoff)
        except requests.HTTPError as e:
            print(f"❌ (Worker) Erro HTTP ao assinar PubSub: {e}. Retentando em {backoff}s...")
            time.sleep(backoff)
        except requests.RequestException as e:
            print(f"❌ (Worker) Erro de conexão ao PubSub: {e}. Retentando em {backoff}s...")
            time.sleep(backoff)
        except KeyboardInterrupt:
            print("(Worker) Encerrando listener de PubSub...")
            break


if __name__ == "__main__":
    main_loop()