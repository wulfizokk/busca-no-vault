"""python -m unittest test_busca -v"""
import json
import tempfile
import unittest
from pathlib import Path

import avaliar
import busca

AQUI = Path(__file__).resolve().parent


class Trechos(unittest.TestCase):
    def test_nenhum_passa_do_limite_e_nada_se_perde(self):
        texto = "\n\n".join(["curto", "x" * 3000, "a" * 700, "b" * 700, "fim"])
        partes = list(busca.trechos(texto))
        self.assertLessEqual(max(map(len, partes)), busca.TRECHO)
        self.assertEqual("".join("".join(partes).split()), "".join(texto.split()))

    def test_nota_vazia(self):
        self.assertEqual(list(busca.trechos("\n\n  \n")), [])


class Busca(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.raiz = Path(tmp.name) / "notas"
        self.db = Path(tmp.name) / "indice.db"
        self.nota("Receitas/Pão de queijo.md", "Polvilho azedo, queijo e ovo.\n\nForno a 180 graus.")
        self.nota("Casa/Internet.md", "O roteador fica na sala. Reiniciar resolve quase tudo.")
        self.nota(".obsidian/interno.md", "polvilho escondido")
        self.nota("node_modules/x/LEIA.md", "polvilho de biblioteca")

    def nota(self, caminho, texto):
        arq = self.raiz / caminho
        arq.parent.mkdir(parents=True, exist_ok=True)
        arq.write_text(texto, "utf-8")

    def achar(self, q, **k):
        return [c for c, _ in busca.buscar(q, db=self.db, **k)]

    def test_acha_sem_acento_e_pula_pasta_interna(self):
        self.assertEqual(busca.indexar(self.raiz, self.db), 2)
        self.assertEqual(self.achar("pao de queijo"), ["Receitas/Pão de queijo.md"])
        self.assertEqual(self.achar("polvilho"), ["Receitas/Pão de queijo.md"])

    def test_nome_da_nota_pesa_mais_que_o_texto(self):
        self.nota("Diario.md", "internet internet internet caiu hoje")
        busca.indexar(self.raiz, self.db)
        self.assertEqual(self.achar("internet")[0], "Casa/Internet.md")

    def test_indexar_de_novo_nao_repete_e_esquece_o_que_saiu(self):
        busca.indexar(self.raiz, self.db)
        (self.raiz / "Casa/Internet.md").rename(self.raiz / "Casa/Rede.md")
        busca.indexar(self.raiz, self.db)
        self.assertEqual(self.achar("roteador"), ["Casa/Rede.md"])

    def test_caractere_estranho_na_pergunta_nao_quebra(self):
        busca.indexar(self.raiz, self.db)
        for q in ('"queijo" AND (', "queijo* NEAR/2", "queijo; DROP TABLE nota"):
            self.assertEqual(self.achar(q)[0], "Receitas/Pão de queijo.md", q)
        self.assertEqual(self.achar("o que é?"), [])

    def test_sem_indice_avisa(self):
        with self.assertRaisesRegex(SystemExit, "indexar"):
            busca.buscar("queijo", db=self.db)

    def test_comparar(self):
        self.nota("Longa.md", "abacate\n\n" + "\n\n".join(["enchimento " * 60] * 20))
        busca.indexar(self.raiz, self.db)
        curto, inteiro = busca.comparar(busca.buscar("abacate", k=1, db=self.db), self.db)
        self.assertLess(curto * 5, inteiro)


class Exemplo(unittest.TestCase):
    def test_exemplo_do_repositorio(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "i.db"
            self.assertEqual(busca.indexar(AQUI / "exemplo", db), 5)
            perguntas = json.loads((AQUI / "exemplo" / "perguntas.json").read_text("utf-8"))
            self.assertEqual([p for p, pos, _ in avaliar.avaliar(perguntas, 3, db) if not pos], [])


if __name__ == "__main__":
    unittest.main()
