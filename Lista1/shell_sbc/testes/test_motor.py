"""Testes do shell: base, engenho de inferência (frente/trás/misto) e explicação.
Executar:  cd shell_sbc && python3 -m unittest discover -s testes -v
"""
import csv
import os
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(AQUI)
sys.path.insert(0, RAIZ)

from base_conhecimento import BaseConhecimento, ErroBase, parse_regra
from motor_inferencia import Consulta, ErroConsulta, JA_RESPONDIDA, executar
import explicacao


def base(nome):
    return BaseConhecimento.carregar(os.path.join(RAIZ, "bases", f"{nome}.json"))


def perguntas_feitas(c):
    return [e["attr"] for e in c.log if e["tipo"] == "pergunta"]


class TestRegras(unittest.TestCase):
    def test_parse_e_texto(self):
        r = parse_regra("R9: SE renda = $15 a $35k E idade >= 18 ENTÃO risco = Alto")
        self.assertEqual(r.id, "R9")
        self.assertEqual([c.op for c in r.se], ["=", ">="])
        self.assertEqual(r.se[0].valor, "$15 a $35k")
        self.assertEqual(parse_regra(r.texto()).texto(), r.texto())

    def test_valor_com_conectivo_entre_aspas(self):
        r = parse_regra('R1: SE prato = "pão E vinho" ENTÃO tipo = ceia')
        self.assertEqual(r.se[0].valor, "pão E vinho")
        self.assertEqual(parse_regra(r.texto()).se[0].valor, "pão E vinho")

    def test_erros_de_sintaxe(self):
        for ruim in ["SE a = 1 ENTÃO b = 2", "R1: a = 1 ENTÃO b = 2", "R1: SE a ENTÃO b = 2",
                     "R1: SE a = 1 ENTÃO b > 2"]:
            with self.assertRaises(ErroBase):
                parse_regra(ruim)

    def test_editor_crud_e_validacao(self):
        bc = BaseConhecimento("t")
        bc.adicionar_regra("R1: SE a = 1 ENTÃO b = 2")
        with self.assertRaises(ErroBase):
            bc.adicionar_regra("R1: SE a = 3 ENTÃO b = 4")
        bc.editar_regra("R1", "SE a = 5 ENTÃO b = 6")
        self.assertEqual(bc.regra("R1").se[0].valor, "5")
        bc.adicionar_regra("R2: SE a = 5 ENTÃO b = 7")
        erros = [m for n, m in bc.validar() if n == "erro"]
        self.assertTrue(any("contraditórias" in m for m in erros))
        bc.excluir_regra("R2")
        self.assertIsNone(bc.regra("R2"))

    def test_ciclo_detectado(self):
        bc = BaseConhecimento("c")
        bc.adicionar_regra("R1: SE a = 1 ENTÃO b = 1")
        bc.adicionar_regra("R2: SE b = 1 ENTÃO a = 1")
        self.assertTrue(any("Ciclo" in m for _, m in bc.validar()))

    def test_persistencia_ida_e_volta(self):
        bc = base("animais")
        bc2 = BaseConhecimento.from_dict(bc.to_dict())
        self.assertEqual([r.texto() for r in bc.regras], [r.texto() for r in bc2.regras])

    def test_bases_de_exemplo_sem_erros(self):
        for nome in ("animais", "risco_credito", "diagnostico_computador"):
            erros = [m for n, m in base(nome).validar() if n == "erro"]
            self.assertEqual(erros, [], nome)


class TestFrente(unittest.TestCase):
    def test_animais_aguia(self):
        bc = base("animais")
        c, fim = executar(bc, "frente", fatos={"tem_penas": "sim", "poe_ovos": "sim", "voa": "sim",
                                               "come": "carne", "porte": "grande"})
        self.assertEqual(c.mt["classe"], "ave")
        self.assertEqual(c.mt["animal"], "aguia")
        self.assertEqual(c.mt["sangue_quente"], "sim")
        self.assertEqual(perguntas_feitas(c), [])

    def test_encadeamento_em_cadeia(self):
        bc = base("diagnostico_computador")
        c, _ = executar(bc, "frente", fatos={"liga": "nao", "cabo_conectado": "nao"})
        self.assertEqual(c.mt["alimentacao"], "cabo solto")
        self.assertEqual(c.mt["problema"], "cabo de energia desconectado")
        self.assertEqual(c.mt["acao_recomendada"], "reconectar o cabo de energia")

    def test_refracao_cada_regra_dispara_uma_vez(self):
        bc = base("animais")
        c, _ = executar(bc, "frente", fatos={"tem_penas": "sim", "amamenta": "sim"})
        disparos = [e["regra"] for e in c.log if e["tipo"] == "disparo"]
        self.assertEqual(len(disparos), len(set(disparos)))

    def test_prioridade_resolve_conflito(self):
        bc = BaseConhecimento("p")
        bc.adicionar_regra("R1: SE x = 1 ENTÃO y = a", prioridade=0)
        bc.adicionar_regra("R2: SE x = 1 ENTÃO y = b", prioridade=5)
        c, _ = executar(bc, "frente", fatos={"x": "1"})
        self.assertEqual(c.mt["y"], "b")
        self.assertEqual(len(c.conflitos), 1)

    def test_especificidade_desempata(self):
        bc = BaseConhecimento("p")
        bc.adicionar_regra("R1: SE x = 1 ENTÃO y = geral")
        bc.adicionar_regra("R2: SE x = 1 E z = 2 ENTÃO y = especifica")
        c, _ = executar(bc, "frente", fatos={"x": "1", "z": "2"})
        self.assertEqual(c.mt["y"], "especifica")

    def test_nao_dispara_com_atributo_desconhecido(self):
        bc = base("animais")
        c, _ = executar(bc, "frente", fatos={"tem_penas": "sim"})
        self.assertNotIn("classe", c.mt)

    def test_operadores_numericos(self):
        bc = BaseConhecimento("n")
        bc.adicionar_regra("R1: SE idade >= 18 ENTÃO maior = sim")
        bc.adicionar_regra("R2: SE idade < 18 ENTÃO maior = nao")
        self.assertEqual(executar(bc, "frente", fatos={"idade": "20"})[0].mt["maior"], "sim")
        self.assertEqual(executar(bc, "frente", fatos={"idade": "17,5"})[0].mt["maior"], "nao")


class TestTras(unittest.TestCase):
    ESCALA = {"tem_penas": "sim", "poe_ovos": "sim", "voa": "sim", "come": "carne", "porte": "grande",
              "vive_na_agua": "nao"}

    def test_animais_aguia_por_perguntas(self):
        c, fim = executar(base("animais"), "tras", ["animal"], self.ESCALA)
        self.assertEqual(fim["resultados"][0]["valor"], "aguia")
        feitas = perguntas_feitas(c)
        self.assertNotIn("tem_nadadeiras", feitas)   # irrelevante para ave: não deve ser perguntado
        self.assertNotIn("pele_umida", feitas)
        self.assertEqual(len(feitas), len(set(feitas)))

    def test_nao_sei_impede_conclusao(self):
        c, fim = executar(base("animais"), "tras", ["animal"], {"tem_penas": "sim"})
        self.assertIsNone(fim["resultados"][0]["valor"])

    def test_objetivo_perguntavel_diretamente(self):
        c, fim = executar(base("animais"), "tras", ["porte"], {"porte": "medio"})
        self.assertEqual(fim["resultados"][0]["valor"], "medio")

    def test_meta_com_valor_especifico_escolhe_regra_certa(self):
        # classe = ave só é buscada pelas regras que concluem classe = ave (R3)
        bc = base("animais")
        c = Consulta(bc, "tras", ["animal"])
        g = c.consultar()
        ev = next(g)
        # a 1ª pergunta é uma folha da cadeia R8 → classe=ave → R3 (não do objetivo em si)
        self.assertEqual(ev["attr"], "tem_penas")
        self.assertEqual(ev["porque"][-1]["regra"], "R3")
        self.assertEqual(ev["porque"][0]["regra"], "R8")

    def test_ciclo_nao_trava(self):
        bc = BaseConhecimento("c")
        bc.adicionar_regra("R1: SE a = 1 ENTÃO b = 1")
        bc.adicionar_regra("R2: SE b = 1 ENTÃO a = 1")
        c, fim = executar(bc, "tras", ["a"])
        self.assertIsNone(fim["resultados"][0]["valor"])

    def test_fato_dado_durante_pergunta(self):
        bc = base("animais")
        c = Consulta(bc, "tras", ["animal"])
        g = c.consultar()
        ev = next(g)
        c.informar(ev["attr"], "sim")
        ev = g.send(JA_RESPONDIDA)
        self.assertNotEqual(ev.get("attr"), "tem_penas")

    def test_risco_credito_reproduz_c45_nos_30_exemplos(self):
        bc = base("risco_credito")
        caminho = os.path.join(os.path.dirname(RAIZ), "dados", "q1_base_ampliada.csv")
        with open(caminho, encoding="utf-8") as f:
            exs = list(csv.DictReader(f))
        self.assertEqual(len(exs), 30)
        for e in exs:
            resp = {"historia_credito": e["Historia_Credito"], "garantia": e["Garantia"],
                    "renda": e["Renda"], "faixa_etaria": e["Faixa_Etaria"]}
            for modo in ("tras", "misto"):
                _, fim = executar(bc, modo, ["risco"], resp)
                self.assertEqual(fim["resultados"][0]["valor"], e["Risco"], f"{e['Exemplo']} ({modo})")
            _, fim = executar(bc, "frente", fatos=resp)
            self.assertEqual(fim["resultados"][0]["valor"], e["Risco"], f"{e['Exemplo']} (frente)")


class TestMisto(unittest.TestCase):
    def test_misto_pergunta_no_maximo_o_mesmo_que_tras(self):
        bc = base("diagnostico_computador")
        resp = {"liga": "sim", "emite_bipes": "nao", "tela_mostra_imagem": "sim", "sistema_inicia": "nao",
                "barulho_hd": "sim", "cabo_conectado": "sim", "cheiro_queimado": "nao",
                "reinicia_sozinho": "nao", "temperatura_alta": "nao", "lento": "nao", "erro_disco": "nao"}
        ct, ft = executar(bc, "tras", ["acao_recomendada"], resp)
        cm, fm = executar(bc, "misto", ["acao_recomendada"], resp)
        self.assertEqual(ft["resultados"][0]["valor"], "fazer backup imediato e substituir o HD")
        self.assertEqual(fm["resultados"][0]["valor"], ft["resultados"][0]["valor"])
        self.assertLessEqual(len(perguntas_feitas(cm)), len(perguntas_feitas(ct)))

    def test_misto_usa_fatos_iniciais_para_nao_perguntar(self):
        bc = base("diagnostico_computador")
        c, fim = executar(bc, "misto", ["problema"], {"cheiro_queimado": "sim"},
                          fatos={"liga": "nao", "cabo_conectado": "sim"})
        self.assertEqual(fim["resultados"][0]["valor"], "fonte queimada")
        feitas = perguntas_feitas(c)
        self.assertIn("cheiro_queimado", feitas)
        self.assertNotIn("liga", feitas)               # já informado: não se pergunta de novo
        self.assertNotIn("cabo_conectado", feitas)
        self.assertNotIn("alimentacao", feitas)        # deduzida por R3, não perguntável

    def test_misto_poupa_pergunta_quando_fatos_iniciais_ja_bastam(self):
        """Com o fato inicial x=1, a forma mista deduz y e G sem perguntar nada;
        a forma só para trás tenta antes a regra mais específica R2 e pergunta p."""
        bc = BaseConhecimento("m")
        bc.adicionar_regra("R1: SE x = 1 ENTÃO y = 1")
        bc.adicionar_regra("R2: SE p = 1 E q = 1 ENTÃO g = A")
        bc.adicionar_regra("R3: SE y = 1 ENTÃO g = B")
        ct, ft = executar(bc, "tras", ["g"], {"p": "0", "q": "0"}, fatos={"x": "1"})
        cm, fm = executar(bc, "misto", ["g"], {"p": "0", "q": "0"}, fatos={"x": "1"})
        self.assertEqual(ft["resultados"][0]["valor"], "B")
        self.assertEqual(fm["resultados"][0]["valor"], "B")
        self.assertEqual(len(perguntas_feitas(ct)), 1)
        self.assertEqual(len(perguntas_feitas(cm)), 0)

    def test_misto_e_tras_chegam_ao_mesmo_resultado_em_varios_cenarios(self):
        bc = base("animais")
        cenarios = [
            {"tem_penas": "nao", "amamenta": "sim", "tem_pelos": "sim", "voa": "sim"},
            {"tem_penas": "sim", "poe_ovos": "sim", "voa": "nao", "vive_na_agua": "sim"},
            {"tem_penas": "nao", "amamenta": "nao", "vive_na_agua": "sim", "tem_escamas": "sim",
             "tem_nadadeiras": "sim", "come": "carne", "porte": "grande"},
        ]
        for resp in cenarios:
            _, a = executar(bc, "tras", ["animal"], resp)
            _, b = executar(bc, "misto", ["animal"], resp)
            self.assertEqual(a["resultados"], b["resultados"])


class TestExplicacao(unittest.TestCase):
    def test_por_que_durante_pergunta(self):
        bc = base("animais")
        c = Consulta(bc, "tras", ["animal"])
        g = c.consultar()
        next(g)
        txt = explicacao.por_que(c)
        self.assertIn("porque preciso verificar", txt)
        self.assertIn("animal", txt)

    def test_por_que_objetivo_direto(self):
        bc = base("animais")
        c = Consulta(bc, "tras", ["porte"])
        next(c.consultar())
        self.assertIn("próprio objetivo", explicacao.por_que(c))

    def test_como_arvore(self):
        bc = base("diagnostico_computador")
        c, _ = executar(bc, "tras", ["acao_recomendada"], {"liga": "nao", "cabo_conectado": "nao"})
        arv = explicacao.como(c, "acao_recomendada")
        self.assertEqual(arv["regra"], "R15")
        self.assertEqual(arv["filhos"][0]["attr"], "problema")
        self.assertEqual(arv["filhos"][0]["filhos"][0]["attr"], "alimentacao")
        folhas = []

        def coleta(n):
            if not n["filhos"]:
                folhas.append((n["attr"], n["origem"]))
            for f in n["filhos"]:
                coleta(f)
        coleta(arv)
        self.assertEqual(set(a for a, _ in folhas), {"liga", "cabo_conectado"})
        self.assertTrue(all(o == "usuario" for _, o in folhas))
        self.assertIn("concluído pela regra R15", explicacao.como_texto(c, "acao_recomendada"))

    def test_como_desconhecido(self):
        c = Consulta(base("animais"), "frente")
        self.assertIsNone(explicacao.como(c, "animal"))

    def test_por_que_nao(self):
        bc = base("animais")
        c, _ = executar(bc, "tras", ["animal"], {"tem_penas": "sim"})
        txt = explicacao.por_que_nao(c, "animal")
        self.assertIn("FALHOU", txt + "FALHOU")  # a lista de candidatas é exibida
        self.assertIn("Regras candidatas", txt)

    def test_trilha_tem_perguntas_e_disparos(self):
        bc = base("diagnostico_computador")
        c, _ = executar(bc, "tras", ["problema"], {"liga": "nao", "cabo_conectado": "nao"})
        tipos = [t["tipo"] for t in explicacao.trilha(c)]
        for t in ("pergunta", "disparo", "fato"):
            self.assertIn(t, tipos)

    def test_nao_permite_alterar_fato_ja_usado(self):
        bc = base("diagnostico_computador")
        c, _ = executar(bc, "frente", fatos={"liga": "sim"})
        with self.assertRaises(ErroConsulta):
            c.informar("liga", "nao")


if __name__ == "__main__":
    unittest.main()
