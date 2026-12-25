#!/usr/bin/env python3
"""Mede se a busca acha a nota certa: para cada pergunta, ela aparece nos k primeiros trechos?

    python avaliar.py perguntas.json [--k 5]

perguntas.json: {"pergunta como você faria": ["pedaço do caminho da nota certa", ...], ...}
Escreva as perguntas sem olhar o nome das notas, senão o resultado sai melhor do que é.
"""
import argparse
import json
import sys
from pathlib import Path

import busca


def avaliar(perguntas, k=5, db=None):
    """Lista de (pergunta, posição da nota certa ou None, caminhos que vieram)."""
    linhas = []
    for pergunta, certos in perguntas.items():
        caminhos = [c for c, _ in busca.buscar(pergunta, k, db)]
        pos = next((i for i, c in enumerate(caminhos, 1) if any(x in c for x in certos)), None)
        linhas.append((pergunta, pos, caminhos))
    return linhas


def main():
    ap = argparse.ArgumentParser(description="Mede o acerto da busca")
    ap.add_argument("perguntas")
    ap.add_argument("--k", type=int, default=5)
    a = ap.parse_args()
    linhas = avaliar(json.loads(Path(a.perguntas).read_text(encoding="utf-8")), a.k)
    for pergunta, pos, caminhos in linhas:
        print(f"{f'{pos}º' if pos else 'ERROU':6} {pergunta}")
        if not pos:
            print("       veio: " + (", ".join(dict.fromkeys(caminhos)) or "nada"))
    certas = [p for _, p, _ in linhas if p]
    print(f"\nacertou {len(certas)} de {len(linhas)} ({certas.count(1)} em 1º lugar)")


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    main()
