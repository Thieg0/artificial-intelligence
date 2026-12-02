"""Experimentos do relatório (questão 5): perguntas feitas por estratégia e transcrição de uma consulta."""
import json
import os
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)

from base_conhecimento import BaseConhecimento
from motor_inferencia import executar
from dialogo import Sessao


def base(n):
    return BaseConhecimento.carregar(os.path.join(AQUI, "bases", f"{n}.json"))


def completar(bc, resp):
    """Atributos de entrada não citados no cenário = 'nao' (booleanos) ou o 1º valor."""
    out = dict(resp)
    for a in bc.atributos:
        if bc.perguntavel(a) and a not in out:
            out[a] = "nao" if bc.atributos[a].get("tipo") == "booleano" else (bc.valores_possiveis(a) or ["?"])[0]
    return out


CEN = {
    "diagnostico_computador": [
        ("cabo solto", ["acao_recomendada"], {"liga": "nao", "cabo_conectado": "nao"}),
        ("fonte queimada", ["acao_recomendada"], {"liga": "nao", "cabo_conectado": "sim", "cheiro_queimado": "sim"}),
        ("memória RAM", ["acao_recomendada"], {"liga": "sim", "emite_bipes": "sim", "padrao_bipes": "contínuos"}),
        ("HD defeituoso", ["acao_recomendada"], {"liga": "sim", "tela_mostra_imagem": "sim", "sistema_inicia": "nao", "barulho_hd": "sim"}),
        ("superaquecimento", ["acao_recomendada"], {"liga": "sim", "tela_mostra_imagem": "sim", "sistema_inicia": "sim", "reinicia_sozinho": "sim", "temperatura_alta": "sim"}),
        ("excesso de programas", ["acao_recomendada"], {"liga": "sim", "tela_mostra_imagem": "sim", "sistema_inicia": "sim", "lento": "sim"}),
    ],
    "animais": [
        ("águia", ["animal"], {"tem_penas": "sim", "poe_ovos": "sim", "voa": "sim", "come": "carne", "porte": "grande", "vive_na_agua": "nao"}),
        ("baleia", ["animal"], {"amamenta": "sim", "vive_na_agua": "sim", "porte": "grande", "tem_penas": "nao"}),
        ("sapo", ["animal"], {"pele_umida": "sim", "tem_escamas": "nao", "poe_ovos": "sim", "porte": "pequeno", "tem_penas": "nao", "amamenta": "nao"}),
        ("pinguim", ["animal"], {"tem_penas": "sim", "poe_ovos": "sim", "voa": "nao", "vive_na_agua": "sim"}),
    ],
}

res = []
for nome, cenarios in CEN.items():
    bc = base(nome)
    for rotulo, obj, resp in cenarios:
        resp = completar(bc, resp)
        linha = {"base": nome, "cenario": rotulo}
        for modo in ("tras", "misto"):
            c, fim = executar(bc, modo, obj, resp)
            linha[modo] = {"perguntas": sum(1 for e in c.log if e["tipo"] == "pergunta"),
                           "disparos": len(c.disparadas), "valor": fim["resultados"][0]["valor"]}
        c, fim = executar(bc, "frente", None, None, fatos=resp)
        linha["frente"] = {"perguntas": 0, "disparos": len(c.disparadas), "valor": c.mt.get(obj[0])}
        linha["total_atributos_entrada"] = len([a for a in bc.atributos if bc.perguntavel(a)])
        res.append(linha)

# transcrição: diagnóstico, cenário HD defeituoso, com POR QUÊ? e COMO?
bc = base("diagnostico_computador")
resp = completar(bc, {"liga": "sim", "tela_mostra_imagem": "sim", "sistema_inicia": "nao", "barulho_hd": "sim"})
s = Sessao(bc, "tras", "acao_recomendada")
linhas = []


def mostra(msgs):
    for m in msgs:
        t = m["texto"]
        pref = {"pergunta": "SISTEMA ? ", "resultado": "SISTEMA ✔ ", "deducao": "SISTEMA ⇒ ", "explicacao": "", "info": "SISTEMA   ", "aviso": "SISTEMA ! "}[m["tipo"]]
        for i, l in enumerate(t.split("\n")):
            linhas.append((pref if i == 0 else " " * len(pref)) + l)


m = s.iniciar()
mostra(m)
fez_por_que = False
for _ in range(20):
    ult = m[-1]
    if ult["tipo"] != "pergunta":
        break
    if not fez_por_que and ult["attr"] == "cabo_conectado" or (not fez_por_que and ult["attr"] == "sistema_inicia"):
        linhas.append("USUÁRIO   por quê?")
        mostra(s.mensagem("por quê?"))
        fez_por_que = True
    r = resp.get(ult["attr"], "nao")
    r_txt = "sim" if r == "sim" else "não"
    linhas.append(f"USUÁRIO   {r_txt}")
    m = s.mensagem(r_txt)
    mostra(m)
linhas.append("USUÁRIO   como?")
mostra(s.mensagem("como?"))
# POR QUE NÃO?: consulta que não conclui
s2 = Sessao(bc, "tras", "problema")
m2 = s2.iniciar()
resp2 = completar(bc, {"liga": "sim", "tela_mostra_imagem": "sim", "sistema_inicia": "sim", "lento": "nao"})
for _ in range(20):
    if m2[-1]["tipo"] != "pergunta":
        break
    r = resp2.get(m2[-1]["attr"], "nao")
    m2 = s2.mensagem("sim" if r == "sim" else "não")
pq = [x["texto"] for x in m2 if x["tipo"] == "resultado"]
nao = s2.mensagem("por que não problema?")[0]["texto"].split("\n")
json.dump({"comparacao": res, "transcricao": linhas, "por_que_nao": {"resultado": pq, "texto": nao}}, open(os.path.join(AQUI, "..", "resultados", "q5_experimentos.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for l in res:
    print(l["base"], l["cenario"], "tras", l["tras"]["perguntas"], "misto", l["misto"]["perguntas"], "frente", l["frente"]["valor"], "| entradas", l["total_atributos_entrada"], "| valor", l["tras"]["valor"], l["misto"]["valor"])
print("\n".join(linhas))
