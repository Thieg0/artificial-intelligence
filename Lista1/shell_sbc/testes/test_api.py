"""Testes da API web (Flask test client) com uma cópia temporária das bases."""
import os
import shutil
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
TMP = tempfile.mkdtemp()
shutil.copytree(os.path.join(RAIZ, "bases"), os.path.join(TMP, "bases"))
os.environ["SBC_BASES"] = os.path.join(TMP, "bases")

import app as servidor  # noqa: E402


class TestAPI(unittest.TestCase):
    def setUp(self):
        self.c = servidor.app.test_client()
        self.sid = None

    def post(self, url, corpo=None, h=None):
        return self.c.post(url, json=corpo or {}, headers=h or ({"X-Sessao": self.sid} if self.sid else {}))

    def test_listar_e_ler(self):
        r = self.c.get("/api/bases").get_json()
        nomes = {b["nome"] for b in r}
        self.assertTrue({"animais", "diagnostico_computador", "risco_credito"} <= nomes)
        b = self.c.get("/api/bases/animais").get_json()
        self.assertEqual(len(b["base"]["regras"]), 16)
        self.assertEqual([v for v in b["validacao"] if v["nivel"] == "erro"], [])

    def test_crud_regra_fato_atributo(self):
        self.assertEqual(self.post("/api/bases", {"nome": "teste1"}).status_code, 201)
        self.assertEqual(self.post("/api/bases", {"nome": "teste1"}).status_code, 400)   # duplicada
        self.assertEqual(self.post("/api/bases", {"nome": "../x"}).status_code, 400)     # nome inválido
        r = self.post("/api/bases/teste1/regras", {"texto": "R1: SE a = 1 ENTÃO b = 2"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.post("/api/bases/teste1/regras", {"texto": "R1: SE a = 1 ENTÃO b = 3"}).status_code, 400)
        self.assertEqual(self.post("/api/bases/teste1/regras", {"texto": "lixo"}).status_code, 400)
        r = self.c.put("/api/bases/teste1/regras/R1", json={"texto": "SE a = 9 ENTÃO b = 2", "prioridade": 3})
        self.assertEqual(r.get_json()["base"]["regras"][0]["prioridade"], 3)
        r = self.c.put("/api/bases/teste1/fatos/a", json={"valor": "9"})
        self.assertEqual(r.get_json()["base"]["fatos"], {"a": "9"})
        r = self.c.put("/api/bases/teste1/atributos/a", json={"rotulo": "o A", "tipo": "numero", "pergunta": "Quanto é A?"})
        self.assertEqual(r.get_json()["base"]["atributos"]["a"]["pergunta"], "Quanto é A?")
        r = self.c.put("/api/bases/teste1/info", json={"objetivos": ["b"], "descricao": "x"})
        self.assertEqual(r.get_json()["base"]["objetivos"], ["b"])
        self.assertTrue(os.path.exists(os.path.join(TMP, "bases", "teste1.json")))   # persistiu
        # consulta usando a base recém-criada: fato da base dispara a regra
        r = self.post("/api/consulta/iniciar", {"base": "teste1", "modo": "frente"}).get_json()
        self.assertIn("b", [f["attr"] for f in r["estado"]["fatos"]])
        self.assertEqual(self.c.delete("/api/bases/teste1/regras/R1").status_code, 200)
        self.assertEqual(self.c.delete("/api/bases/teste1").status_code, 200)
        self.assertEqual(self.c.get("/api/bases/teste1").status_code, 400)

    def test_importar(self):
        dados = self.c.get("/api/bases/risco_credito").get_json()["base"]
        r = self.post("/api/bases", {"nome": "copia_risco", "base": dados})
        self.assertEqual(r.status_code, 201)
        self.assertEqual(len(r.get_json()["base"]["regras"]), 7)

    def test_consulta_tras_completa(self):
        r = self.post("/api/consulta/iniciar", {"base": "diagnostico_computador", "modo": "tras",
                                                "objetivo": "acao_recomendada"}).get_json()
        self.sid = r["sessao"]
        self.assertEqual(r["mensagens"][-1]["tipo"], "pergunta")
        m = self.post("/api/consulta/mensagem", {"texto": "por quê?"}).get_json()
        self.assertEqual(m["mensagens"][0]["tipo"], "explicacao")
        resp = {"liga": "não", "cabo_conectado": "não"}
        ult = r["mensagens"][-1]
        for _ in range(10):
            if ult["tipo"] != "pergunta":
                break
            m = self.post("/api/consulta/mensagem", {"texto": resp.get(ult["attr"], "não")}).get_json()
            ult = m["mensagens"][-1]
        self.assertTrue(m["estado"]["finalizada"])
        fatos = {f["attr"]: f for f in m["estado"]["fatos"]}
        self.assertEqual(fatos["acao_recomendada"]["valor"], "reconectar o cabo de energia")
        self.assertEqual(fatos["acao_recomendada"]["regra"], "R15")
        como = self.c.get("/api/consulta/como?attr=acao_recomendada", headers={"X-Sessao": self.sid}).get_json()
        self.assertEqual(como["arvore"]["regra"], "R15")
        self.assertGreater(len(m["estado"]["trilha"]), 5)

    def test_consulta_frente_com_formulario(self):
        r = self.post("/api/consulta/iniciar", {"base": "risco_credito", "modo": "frente"}).get_json()
        self.sid = r["sessao"]
        self.assertTrue(len(r["estado"]["entradas"]) >= 4)
        m = self.post("/api/consulta/fatos", {"fatos": {"renda": "Acima de $35k", "historia_credito": "Boa"}}).get_json()
        res = [x["texto"] for x in m["mensagens"] if x["tipo"] == "resultado"]
        self.assertTrue(any("Baixo" in t for t in res), res)

    def test_erros_amigaveis(self):
        self.assertEqual(self.post("/api/consulta/mensagem", {"texto": "oi"}).status_code, 400)  # sem sessão
        self.assertEqual(self.post("/api/consulta/iniciar", {"base": "nao_existe"}).status_code, 400)
        self.assertEqual(self.post("/api/consulta/iniciar", {"base": "animais", "modo": "xyz"}).status_code, 400)

    def test_reiniciar(self):
        r = self.post("/api/consulta/iniciar", {"base": "animais", "modo": "tras", "objetivo": "animal"}).get_json()
        self.sid = r["sessao"]
        self.post("/api/consulta/mensagem", {"texto": "sim"})
        m = self.post("/api/consulta/mensagem", {"texto": "reiniciar"}).get_json()
        self.assertTrue(m["reiniciada"])
        self.assertEqual(m["estado"]["fatos"], [])

    def test_pagina_inicial(self):
        r = self.c.get("/")
        self.assertEqual(r.status_code, 200)
        self.assertIn(b"Shell SBC", r.data)
        for f in ("app.js", "estilo.css"):
            self.assertEqual(self.c.get("/static/" + f).status_code, 200)


if __name__ == "__main__":
    unittest.main()
