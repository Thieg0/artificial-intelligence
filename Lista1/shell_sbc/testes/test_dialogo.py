"""Testes do controlador de diálogo (conversas completas, sem web)."""
import os
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from base_conhecimento import BaseConhecimento
from dialogo import Sessao


def base(nome):
    return BaseConhecimento.carregar(os.path.join(RAIZ, "bases", f"{nome}.json"))


def textos(msgs, tipo=None):
    return [m["texto"] for m in msgs if tipo is None or m["tipo"] == tipo]


class TestDialogo(unittest.TestCase):
    def test_conversa_para_tras_com_por_que_e_como(self):
        s = Sessao(base("diagnostico_computador"), "tras", "acao_recomendada")
        m = s.iniciar()
        self.assertEqual(m[-1]["tipo"], "pergunta")
        # POR QUÊ? antes de responder
        e = s.mensagem("por quê?")
        self.assertEqual(e[0]["tipo"], "explicacao")
        self.assertIn("porque preciso verificar", e[0]["texto"])
        # responde as perguntas até concluir
        respostas = {"liga": "não", "cabo_conectado": "não"}
        for _ in range(10):
            ult = m[-1]
            if ult["tipo"] != "pergunta":
                break
            m = s.mensagem(respostas.get(ult["attr"], "não"))
        self.assertTrue(any("reconectar o cabo de energia" in t for t in textos(m, "resultado")))
        # COMO?
        c = s.mensagem("como?")
        self.assertIn("concluído pela regra", c[0]["texto"])
        self.assertIn("informado por você", c[0]["texto"])
        # POR QUE NÃO?
        n = s.mensagem("por que não problema?")
        self.assertEqual(n[0]["tipo"], "explicacao")

    def test_resposta_em_frase_livre_com_fatos_extras(self):
        s = Sessao(base("animais"), "tras", "animal")
        m = s.iniciar()
        self.assertEqual(m[-1]["attr"], "tem_penas")
        # o usuário responde com uma frase que traz outros fatos
        m = s.mensagem("tem penas, voa e é grande")
        self.assertTrue(any("Anotado" in t for t in textos(m, "info")))
        perguntados = [x["attr"] for x in m if x["tipo"] == "pergunta"]
        self.assertNotIn("tem_penas", perguntados)
        self.assertNotIn("voa", perguntados)
        self.assertNotIn("porte", perguntados)

    def test_modo_frente_com_frases(self):
        s = Sessao(base("animais"), "frente")
        s.iniciar()
        m = s.mensagem("O animal tem penas, põe ovos, voa, come carne e é grande")
        self.assertTrue(any("aguia" in t for t in textos(m, "resultado")))
        self.assertTrue(any(x["tipo"] == "deducao" for x in m))
        st = s.estado()
        self.assertIn("animal", [f["attr"] for f in st["fatos"]])
        self.assertTrue(len(st["entradas"]) > 5)

    def test_modo_misto_deduz_apos_cada_resposta(self):
        s = Sessao(base("diagnostico_computador"), "misto", "problema")
        m = s.iniciar()
        for _ in range(12):
            ult = m[-1]
            if ult["tipo"] != "pergunta":
                break
            m = s.mensagem({"liga": "não", "cabo_conectado": "sim", "cheiro_queimado": "sim"}.get(ult["attr"], "não"))
        self.assertTrue(any("fonte queimada" in t for t in textos(m, "resultado")))

    def test_nao_sei_e_resposta_invalida(self):
        s = Sessao(base("animais"), "tras", "animal")
        s.iniciar()
        m = s.mensagem("banana")
        self.assertEqual(m[0]["tipo"], "aviso")
        self.assertEqual(m[-1]["tipo"], "pergunta")     # repete a pergunta
        m = s.mensagem("não sei")
        self.assertTrue(any("desconhecido" in t for t in textos(m, "info")))

    def test_comandos(self):
        s = Sessao(base("animais"), "tras", "animal")
        s.iniciar()
        self.assertIn("Você pode", s.mensagem("ajuda")[0]["texto"])
        self.assertIn("Ainda não sei nada", s.mensagem("fatos")[0]["texto"])

    def test_modo_tras_exige_objetivo_na_base_ou_parametro(self):
        bc = base("animais")
        bc.objetivos = []
        with self.assertRaises(Exception):
            Sessao(bc, "tras")


if __name__ == "__main__":
    unittest.main()
