#!/usr/bin/env python3
"""
Gerenciar pins do IPFS

Uso:
    python scripts/manage_pins.py list
    python scripts/manage_pins.py add QmXXXXX
    python scripts/manage_pins.py remove QmXXXXX
    python scripts/manage_pins.py check QmXXXXX
"""
import argparse
import requests
import sys
import json


IPFS_API = "http://localhost:5001"


def list_pins():
    """Listar todos os pins"""
    print("\n=== Arquivos Pinned no IPFS ===\n")
    
    try:
        response = requests.post(
            f"{IPFS_API}/api/v0/pin/ls",
            params={'type': 'recursive'},
            timeout=10
        )
        response.raise_for_status()
        
        data = response.json()
        pins = data.get('Keys', {})
        
        if not pins:
            print("Nenhum arquivo pinned.")
            return
        
        print(f"Total de pins: {len(pins)}\n")
        
        for cid, info in pins.items():
            pin_type = info.get('Type', 'unknown')
            print(f"  CID: {cid}")
            print(f"  Tipo: {pin_type}")
            print(f"  URL: http://localhost:8080/ipfs/{cid}")
            print()
    
    except Exception as e:
        print(f"ERRO ao listar pins: {e}")
        sys.exit(1)


def add_pin(cid):
    """Adicionar pin a um CID"""
    print(f"\n>> Adicionando pin para: {cid}\n")
    
    try:
        response = requests.post(
            f"{IPFS_API}/api/v0/pin/add",
            params={'arg': cid},
            timeout=30
        )
        response.raise_for_status()
        
        data = response.json()
        pinned_cids = data.get('Pins', [])
        
        print(f"OK - Pin adicionado com sucesso!")
        print(f"CIDs pinned: {', '.join(pinned_cids)}")
        print(f"\nO arquivo agora esta disponivel permanentemente na rede.")
    
    except requests.exceptions.HTTPError as e:
        if e.response.status_code == 500:
            print(f"ERRO: CID nao encontrado ou invalido")
        else:
            print(f"ERRO HTTP {e.response.status_code}: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"ERRO: {e}")
        sys.exit(1)


def remove_pin(cid):
    """Remover pin de um CID"""
    print(f"\n>> Removendo pin de: {cid}\n")
    
    response = input("AVISO: Arquivo pode ser removido pelo garbage collector. Continuar? (s/N): ")
    if response.lower() != 's':
        print("Operacao cancelada.")
        return
    
    try:
        response = requests.post(
            f"{IPFS_API}/api/v0/pin/rm",
            params={'arg': cid},
            timeout=10
        )
        response.raise_for_status()
        
        data = response.json()
        removed = data.get('Pins', [])
        
        print(f"OK - Pin removido com sucesso!")
        print(f"CIDs: {', '.join(removed)}")
    
    except Exception as e:
        print(f"ERRO: {e}")
        sys.exit(1)


def check_pin(cid):
    """Verificar se um CID esta pinned"""
    print(f"\n>> Verificando pin: {cid}\n")
    
    try:
        response = requests.post(
            f"{IPFS_API}/api/v0/pin/ls",
            params={'arg': cid},
            timeout=5
        )
        
        if response.status_code == 200:
            data = response.json()
            pins = data.get('Keys', {})
            
            if cid in pins:
                pin_type = pins[cid].get('Type', 'unknown')
                print(f"OK - Arquivo ESTA PINNED")
                print(f"Tipo: {pin_type}")
                print(f"\nO arquivo esta disponivel permanentemente na rede.")
            else:
                print(f"AVISO - Arquivo NAO esta pinned")
                print(f"\nO arquivo pode ser removido pelo garbage collector.")
        else:
            print(f"AVISO - Arquivo NAO encontrado ou NAO pinned")
    
    except Exception as e:
        print(f"ERRO: {e}")
        sys.exit(1)


def get_pin_stats():
    """Estatisticas de pins"""
    print("\n=== Estatisticas de Pins ===\n")
    
    try:
        # Listar pins
        response = requests.post(
            f"{IPFS_API}/api/v0/pin/ls",
            params={'type': 'recursive'},
            timeout=10
        )
        response.raise_for_status()
        data = response.json()
        total_pins = len(data.get('Keys', {}))
        
        # Obter stats do repo
        response = requests.post(f"{IPFS_API}/api/v0/repo/stat", timeout=5)
        response.raise_for_status()
        stats = response.json()
        
        repo_size = stats.get('RepoSize', 0)
        storage_max = stats.get('StorageMax', 0)
        num_objects = stats.get('NumObjects', 0)
        
        print(f"Total de pins: {total_pins}")
        print(f"Total de objetos: {num_objects}")
        print(f"Tamanho do repositorio: {repo_size / (1024*1024):.2f} MB")
        print(f"Capacidade maxima: {storage_max / (1024*1024*1024):.2f} GB")
        print(f"Uso: {(repo_size/storage_max)*100:.2f}%")
    
    except Exception as e:
        print(f"ERRO: {e}")


def main():
    parser = argparse.ArgumentParser(description="Gerenciar pins do IPFS")
    subparsers = parser.add_subparsers(dest='command', help='Comandos')
    
    # List
    subparsers.add_parser('list', help='Listar todos os pins')
    
    # Add
    add_parser = subparsers.add_parser('add', help='Adicionar pin')
    add_parser.add_argument('cid', help='CID para adicionar pin')
    
    # Remove
    rm_parser = subparsers.add_parser('remove', help='Remover pin')
    rm_parser.add_argument('cid', help='CID para remover pin')
    
    # Check
    check_parser = subparsers.add_parser('check', help='Verificar se CID esta pinned')
    check_parser.add_argument('cid', help='CID para verificar')
    
    # Stats
    subparsers.add_parser('stats', help='Estatisticas de pins')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    if args.command == 'list':
        list_pins()
    elif args.command == 'add':
        add_pin(args.cid)
    elif args.command == 'remove':
        remove_pin(args.cid)
    elif args.command == 'check':
        check_pin(args.cid)
    elif args.command == 'stats':
        get_pin_stats()


if __name__ == "__main__":
    main()
