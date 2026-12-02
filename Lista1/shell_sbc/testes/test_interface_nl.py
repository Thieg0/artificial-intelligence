"""Testes do módulo de interface em linguagem natural."""
import os
import sys
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from base_conhecimento import BaseConhecimento
import interface_nl as nl


def base(nome):
    return BaseConhecimento.carregar(os.path.join(RAIZ, "bases", f"{nome}.json"))


class TestRespostas(unittest.TestCase):
    def setUp(self):
        self.an = base("animais")
        self.rc = base("risco_credito")

    def r(self, bc, attr, txt):
        return nl.interpretar_resposta(bc, attr, txt)

    def test_booleano(self):
        for txt in ["sim", "Sim!", "claro", "com certeza", "tem"]:
            self.assertEqual(self.r(self.an, "voa", txt)["valor"], "sim", txt)
        for txt in ["não", "nao", "Não, nunca", "jamais"]:
            self.assertEqual(self.r(self.an, "voa", txt)["valor"], "nao", txt)
        self.assertEqual(self.r(self.an, "voa", "não sei")["estado"], "nao_sei")
        self.assertEqual(self.r(self.an, "voa", "banana")["estado"], "ambiguo")

    def test_enum_por_nome_numero_e_negacao(self):
        self.assertEqual(self.r(self.an, "porte", "grande")["valor"], "grande")
        self.assertEqual(self.r(self.an, "porte", "é GRANDE sim")["valor"], "grande")
        self.assertEqual(self.r(self.an, "come", "2")["valor"], "plantas")
        self.assertEqual(self.r(self.rc, "garantia", "não tem garantia nenhuma")["valor"], "Nenhuma")  # dupla negação enfática
        self.assertEqual(self.r(self.rc, "garantia", "adequada")["valor"], "Adequada")
        self.assertEqual(self.r(self.an, "come", "nao é carne")["estado"], "ambiguo")  # 2 opções restantes
        self.assertEqual(self.r(self.rc, "garantia", "não é adequada")["valor"], "Nenhuma")  # sobra 1

    def test_enum_com_simbolos(self):
        self.assertEqual(self.r(self.rc, "renda", "acima de 35k")["valor"], "Acima de $35k")
        self.assertEqual(self.r(self.rc, "renda", "15 a 35k")["valor"], "$15 a $35k")
        self.assertEqual(self.r(self.rc, "renda", "1")["valor"], "$0 a $15k")

    def test_numero(self):
        bc = BaseConhecimento("n")
        bc.adicionar_regra("R1: SE idade >= 18 ENTÃO maior = sim")
        self.assertEqual(self.r(bc, "idade", "tenho 21 anos")["valor"], "21")
        self.assertEqual(self.r(bc, "idade", "17,5")["valor"], "17.5")


class TestFatosLivres(unittest.TestCase):
    def test_frase_com_negacao_e_valores(self):
        bc = base("animais")
        f, _ = nl.extrair_fatos(bc, "O animal tem penas e não voa. Ele é grande e come carne")
        self.assertEqual(f.get("tem_penas"), "sim")
        self.assertEqual(f.get("voa"), "nao")
        self.assertEqual(f.get("porte"), "grande")
        self.assertEqual(f.get("come"), "carne")

    def test_sem_x_equivale_a_nao_tem_x(self):
        bc = base("animais")
        f, _ = nl.extrair_fatos(bc, "sem penas, vive na água")
        self.assertEqual(f.get("tem_penas"), "nao")
        self.assertEqual(f.get("vive_na_agua"), "sim")

    def test_forma_explicita(self):
        bc = base("risco_credito")
        f, _ = nl.extrair_fatos(bc, "renda = Acima de $35k; historia_credito = Boa")
        self.assertEqual(f, {"renda": "Acima de $35k", "historia_credito": "Boa"})

    def test_nao_extrai_atributos_derivados(self):
        bc = base("animais")
        f, _ = nl.extrair_fatos(bc, "a classe é ave")
        self.assertNotIn("classe", f)


class TestIntencoes(unittest.TestCase):
    def test_intencoes(self):
        bc = base("animais")
        c = lambda t: nl.classificar(bc, t)
        self.assertEqual(c("por quê?")["intencao"], "por_que")
        self.assertEqual(c("Por que?")["intencao"], "por_que")
        self.assertEqual(c("como?")["intencao"], "como")
        self.assertEqual(c("como chegou na classe do animal?")["attr"], "classe")
        self.assertEqual(c("por que não animal?")["intencao"], "por_que_nao")
        self.assertEqual(c("por que não animal?")["attr"], "animal")
        self.assertEqual(c("reiniciar")["intencao"], "reiniciar")
        self.assertEqual(c("sim")["intencao"], "dado")


if __name__ == "__main__":
    unittest.main()
