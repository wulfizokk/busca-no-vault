# busca-no-vault

Busca local em notas do **Obsidian** (ou qualquer pasta de `.md`), feita para a **IA ler menos**. Em vez de abrir notas inteiras, o agente recebe só os trechos que respondem, com o caminho de cada nota.

*English: local full-text search over Markdown notes (SQLite FTS5) that hands AI agents only the relevant passages. No dependencies, no API.*

- Um arquivo Python, sem instalar nada.
- Não usa IA, internet nem chave. As notas não saem do computador.
- Acha sem acento: `reuniao` encontra `Reunião`.

## Usar

Precisa de Python 3.8+.

```bash
python busca.py indexar "C:/Users/voce/MeuVault"
python busca.py buscar "prazo da gráfica depois da arte" --k 4 --comparar
```

```
--- [Trabalho/Reunião com a gráfica.md]
# Reunião com a gráfica

Prazo combinado: 5 dias úteis depois da arte aprovada.
...
```

Mudou bastante coisa nas notas? Rode o `indexar` de novo: ele refaz o índice inteiro.

## Ligar no seu agente

No `CLAUDE.md` (ou `AGENTS.md`), algo assim basta:

```
Para procurar nas notas, rode primeiro:
  python -X utf8 C:/ferramentas/busca-no-vault/busca.py buscar "<termo>" --k 4
Só abra a nota inteira se o trecho não bastar.
```

## Funciona mesmo?

Medi no meu vault, com 3.956 notas e 24 perguntas de verdade:

| Medida | Resultado |
|---|---|
| Nota certa entre os 5 primeiros trechos | 22 de 24 |
| Nota certa em 1º lugar | 19 de 24 |
| Texto entregue ao modelo | 89% menor que abrir as mesmas notas inteiras |
| Tempo para indexar | cerca de 1 minuto e meio |

Leia com cuidado: as perguntas são minhas, ajustei a busca olhando para elas, e a conta de tokens é uma estimativa (caracteres ÷ 4). Meça no seu:

```bash
python avaliar.py exemplo/perguntas.json
```

Copie esse arquivo e troque pelas suas perguntas. A pasta `exemplo` traz notas inventadas para testar antes.

## Como funciona

As notas são cortadas em trechos de até 1.200 caracteres e guardadas num índice SQLite FTS5. A pergunta vira uma busca por palavras, e o nome da nota pesa 6 vezes mais que o texto. Pastas que começam com ponto (`.obsidian`, `.git`), `node_modules` e parecidas ficam de fora.

O índice guarda uma cópia do texto das notas e fica fora do vault, em `%LOCALAPPDATA%/busca-no-vault` no Windows e `~/.cache/busca-no-vault` no Linux e no Mac. Para mudar, use a variável `BUSCA_VAULT_DB`.

## Limites

- Procura palavra, não sentido: "carro" não acha uma nota que só fala em "automóvel".
- Palavras com menos de 3 letras são ignoradas.

## Testes

```bash
python -m unittest test_busca
```

## Licença

MIT.
