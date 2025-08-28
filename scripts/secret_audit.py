#!/usr/bin/env python3
"""Varredura simples por possíveis credenciais em arquivos de texto do repositório.

Saída: imprime achados; retorna código 1 se encontrar algo.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PATTERNS = {
    'AWS Access Key ID': re.compile(r'AKIA[0-9A-Z]{16}'),
    'AWS Secret Access Key': re.compile(r'(?i)aws(.{0,20})?secret(.{0,20})?key'),
    'Private RSA Key': re.compile(r'-----BEGIN RSA PRIVATE KEY-----'),
    'Generic Password-like': re.compile(r'password\s*[:=]\s*\S+', re.IGNORECASE),
}

found = []
for p in ROOT.rglob('*'):
    if p.is_file():
        try:
            text = p.read_text(errors='ignore')
        except Exception:
            continue
        for name, pat in PATTERNS.items():
            if pat.search(text):
                found.append((str(p.relative_to(ROOT)), name))

if found:
    print('POSSIVEIS CREDENCIAIS ENCONTRADAS:')
    for f, typ in found:
        print(f'- {f}: {typ}')
    sys.exit(1)
else:
    print('Nenhuma credencial óbvia encontrada')
    sys.exit(0)
