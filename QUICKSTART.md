# 🚀 Guia Rápido de Início

Este guia permite que você tenha o sistema funcionando em 5 minutos.

## Passo 1: Iniciar o Sistema (2 min)

```bash
# No diretório do projeto
docker-compose up --build
```

**Aguarde** até ver a mensagem:
```
System is ready!
```

## Passo 2: Verificar Status (30 seg)

Abra outro terminal e execute:

```bash
curl http://localhost:8000/health
```

Deve retornar:
```json
{
  "status": "healthy",
  "ipfs_connected": true,
  ...
}
```

## Passo 3: Adicionar um Documento (1 min)

### Opção A: Criar um arquivo de teste

```bash
# Windows PowerShell
echo "Inteligencia artificial e machine learning sao areas fascinantes da ciencia da computacao. Deep learning revolucionou o processamento de imagens e linguagem natural." > teste.txt

# Linux/Mac
echo "Inteligencia artificial e machine learning sao areas fascinantes da ciencia da computacao. Deep learning revolucionou o processamento de imagens e linguagem natural." > teste.txt
```

### Opção B: Usar script Python

```bash
python scripts/publish_document.py teste.txt
```

### Opção C: Manualmente via API

```bash
# 1. Adicionar ao IPFS
curl -X POST -F "file=@teste.txt" http://localhost:5001/api/v0/add

# Copie o "Hash" retornado (CID), por exemplo: QmXXX...

# 2. Publicar no PubSub
curl -X POST "http://localhost:5001/api/v0/pubsub/pub?arg=local-doc-indexing&arg={\"cid\":\"QmXXX...\",\"filename\":\"teste.txt\"}"
```

## Passo 4: Buscar Documentos (30 seg)

Aguarde ~5-10 segundos para o documento ser processado, então:

```bash
curl -X POST http://localhost:8000/search \
  -H "Content-Type: application/json" \
  -d '{"query": "inteligencia artificial"}'
```

Ou use o script Python:

```bash
python scripts/search_documents.py "inteligencia artificial"
```

## 🎉 Pronto!

Agora você pode:

1. **Ver documentação interativa**: http://localhost:8000/docs
2. **Adicionar mais documentos**: Use os scripts em `scripts/`
3. **Conectar IPFS Desktop**: Veja instruções no README.md

## 📚 Próximos Passos

- Configure o IPFS Desktop para trabalhar em rede com o container
- Adicione seus documentos reais (.pdf, .docx, .md)
- Experimente diferentes queries de busca
- Ajuste os parâmetros em `docker-compose.yml`

## 🆘 Problemas?

```bash
# Ver logs
docker-compose logs -f

# Reiniciar
docker-compose restart

# Limpar tudo e recomeçar
docker-compose down -v
docker-compose up --build
```

Veja troubleshooting completo no [README.md](README.md#troubleshooting).
