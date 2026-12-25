#!/usr/bin/env python3
"""Busca local em notas Markdown (Obsidian ou qualquer pasta de .md), feita para IA ler menos.

Em vez de o modelo abrir notas inteiras, um índice no seu computador devolve só os trechos que
respondem, com o caminho da nota de onde cada um saiu. Não usa IA, internet nem chave.

    python busca.py indexar <pasta das notas>
    python busca.py buscar "consulta" [--k 5] [--comparar]

--comparar mostra quanto o modelo leria nas notas inteiras contra os trechos (estimativa: caracteres / 4).
O índice fica fora da pasta das notas. Para escolher o lugar, use a variável BUSCA_VAULT_DB.
"""
import argparse
import os
import re
import sqlite3
import sys
from pathlib import Path

PULAR = {"node_modules", "__pycache__", "venv", "worktrees"}  # pasta que começa com ponto também fica de fora
TRECHO = 1200     # tamanho máximo de cada trecho, em caracteres
PESO_NOME = 6.0   # quanto o nome da nota vale mais que o texto dela
PARADAS = {"que", "por", "como", "para", "com", "uma", "dos", "das", "nos", "nas", "foi", "sobre", "depois", "pelo",
           "pela", "seus", "sua", "cada", "qual", "onde", "quando", "the", "and", "for", "with", "how", "what"}


def arquivo_do_indice():
    if os.environ.get("BUSCA_VAULT_DB"):
        return Path(os.environ["BUSCA_VAULT_DB"])
    base = os.environ.get("LOCALAPPDATA") or os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache"
    return Path(base) / "busca-no-vault" / "indice.db"


def tokens(caracteres):
    return (caracteres + 3) // 4  # estimativa grosseira, igual para os dois lados da comparação


def trechos(texto):
    """Junta parágrafos até TRECHO caracteres; parágrafo maior que isso é partido."""
    atual = ""
    for par in re.split(r"\n\s*\n", texto):
        for i in range(0, max(len(par), 1), TRECHO):
            parte = par[i:i + TRECHO]
            if atual and len(atual) + len(parte) > TRECHO:
                yield atual.strip()
                atual = ""
            atual += parte + "\n\n"
    if atual.strip():
        yield atual.strip()


def notas(raiz):
    for pasta, subpastas, arquivos in os.walk(raiz):
        subpastas[:] = [d for d in subpastas if d not in PULAR and not d.startswith(".")]
        for nome in arquivos:
            if nome.lower().endswith(".md"):
                yield Path(pasta) / nome


def indexar(raiz, db=None):
    """Refaz o índice inteiro. Devolve quantas notas entraram."""
    raiz = Path(raiz)
    if not raiz.is_dir():
        raise SystemExit(f"pasta não encontrada: {raiz}")
    db = Path(db or arquivo_do_indice())
    db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db)
    try:
        with con:  # tudo numa transação: se falhar no meio, o índice antigo continua valendo
            con.execute("DROP TABLE IF EXISTS trecho")
            con.execute("DROP TABLE IF EXISTS nota")
            con.execute("CREATE VIRTUAL TABLE trecho USING fts5(corpo, nome, caminho UNINDEXED, "
                        "tokenize='unicode61 remove_diacritics 2')")
            con.execute("CREATE TABLE nota(caminho TEXT PRIMARY KEY, tamanho INTEGER)")
            n = 0
            for arq in notas(raiz):
                try:
                    texto = arq.read_text(encoding="utf-8-sig")
                except (UnicodeDecodeError, OSError):
                    print(f"pulei (não consegui ler): {arq}", file=sys.stderr)
                    continue
                caminho = arq.relative_to(raiz).as_posix()
                nome = re.sub(r"[-_/.]+", " ", caminho[:-3])
                con.execute("INSERT INTO nota VALUES (?, ?)", (caminho, len(texto)))
                con.executemany("INSERT INTO trecho(corpo, nome, caminho) VALUES (?, ?, ?)",
                                ((t, nome, caminho) for t in trechos(texto)))
                n += 1
        return n
    finally:
        con.close()


def consulta(pergunta):
    """Pergunta em português -> consulta do FTS5: palavras de 3 letras ou mais, ligadas por OU."""
    termos = [t for t in re.findall(r"\w{3,}", pergunta) if t.lower() not in PARADAS]
    return " OR ".join(f'"{t}"' for t in termos)


def buscar(pergunta, k=5, db=None):
    """Lista de (caminho, trecho), do mais para o menos parecido com a pergunta."""
    db = Path(db or arquivo_do_indice())
    if not db.exists():
        raise SystemExit("ainda não há índice: rode primeiro  python busca.py indexar <pasta>")
    q = consulta(pergunta)
    if not q:
        return []
    con = sqlite3.connect(db)
    try:
        return con.execute("SELECT caminho, corpo FROM trecho WHERE trecho MATCH ? "
                           "ORDER BY bm25(trecho, 1.0, ?) LIMIT ?", (q, PESO_NOME, k)).fetchall()
    finally:
        con.close()


def comparar(achados, db=None):
    """(tokens dos trechos, tokens das notas inteiras de onde eles saíram)."""
    caminhos = {c for c, _ in achados}
    con = sqlite3.connect(db or arquivo_do_indice())
    try:
        inteiras = sum(con.execute("SELECT tamanho FROM nota WHERE caminho = ?", (c,)).fetchone()[0] for c in caminhos)
    finally:
        con.close()
    return sum(tokens(len(t)) for _, t in achados), tokens(inteiras)


def main():
    ap = argparse.ArgumentParser(description="Busca local em notas Markdown, para IA ler menos")
    sub = ap.add_subparsers(dest="acao", required=True)
    sub.add_parser("indexar", help="lê a pasta e refaz o índice").add_argument("pasta")
    b = sub.add_parser("buscar", help="mostra os trechos que respondem")
    b.add_argument("consulta")
    b.add_argument("--k", type=int, default=5, help="quantos trechos (padrão: 5)")
    b.add_argument("--comparar", action="store_true", help="mostra a economia estimada")
    a = ap.parse_args()
    if a.acao == "indexar":
        print(f"{indexar(a.pasta)} notas em {arquivo_do_indice()}")
        return
    achados = buscar(a.consulta, a.k)
    for caminho, texto in achados:
        print(f"--- [{caminho}]\n{texto}\n")
    if not achados:
        print("nada encontrado")
    elif a.comparar:
        curto, inteiro = comparar(achados)
        print(f"[medida] trechos: ~{curto} tokens | notas inteiras: ~{inteiro} tokens")


if __name__ == "__main__":
    for saida in (sys.stdout, sys.stderr):
        if hasattr(saida, "reconfigure"):
            saida.reconfigure(encoding="utf-8")
    main()
