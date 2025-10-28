# 📌 Guia de Pinning no IPFS

## O que é Pinning?

**Pin** = Fixar um arquivo no IPFS para que ele **não seja removido** pelo garbage collector.

- ✅ **Pinned**: Arquivo permanece disponível para a rede
- ❌ **Não pinned**: Pode ser removido para liberar espaço

---

## 🔍 Verificar Pins

### Via Script Python

```bash
# Listar todos os pins
python scripts/manage_pins.py list

# Verificar um CID específico
python scripts/manage_pins.py check QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB

# Ver estatísticas
python scripts/manage_pins.py stats
```

### Via PowerShell

```powershell
# Listar todos os pins
Invoke-RestMethod "http://localhost:5001/api/v0/pin/ls?type=recursive" | ConvertTo-Json

# Verificar CID específico
$cid = "QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB"
Invoke-RestMethod "http://localhost:5001/api/v0/pin/ls?arg=$cid"
```

### Via Docker

```bash
# Listar pins
docker exec ipfs-faiss-indexer ipfs pin ls

# Verificar CID
docker exec ipfs-faiss-indexer ipfs pin ls QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB
```

---

## ➕ Adicionar Pin

### Via Script Python

```bash
python scripts/manage_pins.py add QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB
```

### Via PowerShell

```powershell
$cid = "QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB"
Invoke-RestMethod "http://localhost:5001/api/v0/pin/add?arg=$cid" -Method POST
```

### Via Docker

```bash
docker exec ipfs-faiss-indexer ipfs pin add QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB
```

---

## ➖ Remover Pin

⚠️ **CUIDADO**: Arquivos não pinned podem ser removidos!

### Via Script Python

```bash
python scripts/manage_pins.py remove QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB
```

### Via PowerShell

```powershell
$cid = "QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB"
Invoke-RestMethod "http://localhost:5001/api/v0/pin/rm?arg=$cid" -Method POST
```

---

## 🌍 Compartilhar Arquivos na Rede IPFS

### 1. Arquivo Já Está Pinned

Quando você faz upload com `ipfs add` ou o script `upload_direct.py`, o arquivo **já fica pinned automaticamente**.

### 2. Compartilhar o CID

Você pode compartilhar o CID de 3 formas:

#### a) Via Gateway Pública IPFS

```
https://ipfs.io/ipfs/QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB
```

⚠️ **Nota**: Funciona apenas se algum peer tiver o arquivo. Como você está em rede local offline, use o gateway local.

#### b) Via Gateway Local

```
http://localhost:8080/ipfs/QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB
```

#### c) Via Outro Peer IPFS

Se outro computador na sua rede local tiver IPFS rodando:

```bash
# No outro computador
ipfs get QmTvYK7W8iortQaRAJixki6MBNu5fyLy4kd8UbBuEDTQPB
```

---

## 🔗 Conectar com Outros Peers

### Ver seu Peer ID

```bash
docker exec ipfs-faiss-indexer ipfs id
```

Output:
```json
{
  "ID": "12D3KooWLqCsRPJysRDaSEBgZJWXXYyy9wnwEoRpN3YfEhYTCPsw",
  "Addresses": [
    "/ip4/172.19.0.2/tcp/4001"
  ]
}
```

### Conectar Outro Peer ao Seu Nó

No outro computador com IPFS:

```bash
# Formato: /ip4/<IP_DO_CONTAINER>/tcp/4001/p2p/<PEER_ID>
ipfs swarm connect /ip4/172.19.0.2/tcp/4001/p2p/12D3KooWLqCsRPJysRDaSEBgZJWXXYyy9wnwEoRpN3YfEhYTCPsw
```

### Ver Peers Conectados

```bash
docker exec ipfs-faiss-indexer ipfs swarm peers
```

---

## 🛡️ Boas Práticas

### 1. Sempre Pin Arquivos Importantes

```bash
# Após adicionar arquivo ao IPFS
ipfs pin add <CID>
```

### 2. Fazer Backup do Repositório IPFS

O repositório fica em: `/data/ipfs` (dentro do container)

Volume Docker: `ipfsfaiss_ipfs-data`

```bash
# Backup do volume
docker run --rm -v ipfsfaiss_ipfs-data:/data -v $(pwd):/backup ubuntu tar czf /backup/ipfs-backup.tar.gz /data
```

### 3. Monitorar Espaço em Disco

```bash
python scripts/manage_pins.py stats
```

### 4. Limpar Arquivos Não Pinned (Garbage Collection)

```bash
docker exec ipfs-faiss-indexer ipfs repo gc
```

⚠️ **CUIDADO**: Isso remove TODOS os arquivos não pinned!

---

## 📊 Verificar Status dos Seus Arquivos

```bash
# Listar todos os arquivos pinned
python scripts/manage_pins.py list

# Ver estatísticas
python scripts/manage_pins.py stats
```

---

## 🔄 Workflow Completo

```bash
# 1. Upload do arquivo (já faz pin automaticamente)
python scripts/upload_direct.py meu_arquivo.pdf

# Output: CID: QmXXXXXXXXXXXXX

# 2. Verificar se está pinned
python scripts/manage_pins.py check QmXXXXXXXXXXXXX

# 3. Indexar no FAISS
$body = @{ cid = 'QmXXXXXXXXXXXXX'; filename = 'meu_arquivo.pdf' } | ConvertTo-Json
Invoke-RestMethod -Uri http://localhost:8000/index -Method POST -Body $body -ContentType 'application/json'

# 4. Buscar
$body = @{ query = 'termo de busca' } | ConvertTo-Json
Invoke-RestMethod -Uri http://localhost:8000/search -Method POST -Body $body -ContentType 'application/json'

# 5. Acessar arquivo via gateway
# http://localhost:8080/ipfs/QmXXXXXXXXXXXXX
```

---

## ❓ FAQ

### Q: Quando devo fazer pin?

**A:** O comando `ipfs add` já faz pin automaticamente. Você só precisa fazer pin manualmente se:
- Baixou um arquivo de outro peer (`ipfs get`)
- Quer garantir que não seja removido

### Q: Como saber se meu arquivo está disponível para outros peers?

**A:** 
1. Verifique se está pinned: `python scripts/manage_pins.py check <CID>`
2. Verifique se há peers conectados: `docker exec ipfs-faiss-indexer ipfs swarm peers`
3. Teste o acesso: `http://localhost:8080/ipfs/<CID>`

### Q: Quanto espaço meus arquivos estão usando?

**A:** 
```bash
python scripts/manage_pins.py stats
```

### Q: Como remover arquivos antigos?

**A:**
```bash
# 1. Remover pin
python scripts/manage_pins.py remove <CID>

# 2. Garbage collection
docker exec ipfs-faiss-indexer ipfs repo gc
```

---

## 🎯 Resumo

| Ação | Comando |
|------|---------|
| Listar pins | `python scripts/manage_pins.py list` |
| Verificar pin | `python scripts/manage_pins.py check <CID>` |
| Adicionar pin | `python scripts/manage_pins.py add <CID>` |
| Remover pin | `python scripts/manage_pins.py remove <CID>` |
| Estatísticas | `python scripts/manage_pins.py stats` |
| Ver peers | `docker exec ipfs-faiss-indexer ipfs swarm peers` |
| Garbage collection | `docker exec ipfs-faiss-indexer ipfs repo gc` |

---

✅ **Por padrão, seus arquivos JÁ ESTÃO PINNED quando você usa `upload_direct.py`!**
