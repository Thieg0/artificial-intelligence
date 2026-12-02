"""Questão 1: gera os cálculos passo a passo, regras e comparação (item iv).
Saída: resultados/q1.json (consumido pelo gerador do relatório) e q1.txt (legível)."""
import json
import os
from arvores import *

os.makedirs("resultados", exist_ok=True)
dados = carregar("dados/q1_base_ampliada.csv")
saida = {}
txt = []

# --- distribuição da base
saida["n"] = len(dados)
saida["dist"] = dict(sorted(contagem(dados).items()))
saida["entropia_raiz"] = entropia(dados)
saida["gini_raiz"] = gini(dados)

arvs = {}
for nome, fn in [("ID3", id3), ("C4.5", c45), ("CART", cart)]:
    arv, trace = fn(dados)
    arvs[nome] = arv
    d = {
        "arvore": texto_arvore(arv),
        "regras": [{"conds": c, "classe": cl, "n": n, "dist": dist} for c, cl, n, dist in regras(arv)],
        "folhas": n_folhas(arv),
        "profundidade": profundidade(arv),
        "acc_treino": sum(prever(arv, e) == e[CLASSE] for e in dados) / len(dados),
    }
    if nome in ("ID3", "C4.5"):
        d["trace"] = [
            {"caminho": t["caminho"], "n": t["n"], "dist": t["dist"], "entropia": t["entropia"],
             "tabela": [{"attr": a, "ganho": g, "split_info": si, "razao": gr} for a, g, si, gr in t["tabela"]],
             "escolhido": t["escolhido"], "regra": t["regra"]}
            for t in trace
        ]
    else:
        d["trace"] = [
            {"caminho": t["caminho"], "n": t["n"], "dist": t["dist"], "gini": t["gini"],
             "melhores": [{"attr": a, "esq": list(e), "dir": list(di), "gini": g}
                          for a, e, di, g in sorted(t["cand"], key=lambda x: (x[3], ATRIBUTOS.index(x[0])))[:6]],
             "escolhido": {"attr": t["escolhido"][0], "esq": list(t["escolhido"][1]),
                           "dir": list(t["escolhido"][2]), "gini": t["escolhido"][3]}}
            for t in trace
        ]
    saida[nome] = d
    txt.append("=" * 70 + f"\n{nome}\n" + "\n".join(d["arvore"]) + "\n" + "\n".join(texto_regras(arv)))

# --- validação leave-one-out (suporta a escolha do item iv)
loo = {}
for nome, fn in [("ID3", id3), ("C4.5", c45), ("CART", cart)]:
    acertos = 0
    erros = []
    for i, e in enumerate(dados):
        treino = dados[:i] + dados[i + 1:]
        arv, _ = fn(treino)
        p = prever(arv, e)
        if p == e[CLASSE]:
            acertos += 1
        else:
            erros.append(e["Exemplo"])
    loo[nome] = {"acc": acertos / len(dados), "erros": erros}
    saida[nome]["loo"] = loo[nome]
    txt.append(f"LOO {nome}: acc={acertos / len(dados):.3f} erros={erros}")

# --- métricas de tamanho das bases de regras
for nome in ("ID3", "C4.5", "CART"):
    rs = saida[nome]["regras"]
    saida[nome]["n_regras"] = len(rs)
    saida[nome]["media_conds"] = sum(len(r["conds"]) for r in rs) / len(rs)
    saida[nome]["min_cobertura"] = min(r["n"] for r in rs)
    saida[nome]["regras_cobertura1"] = sum(1 for r in rs if r["n"] == 1)

json.dump(saida, open("resultados/q1.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
open("resultados/q1.txt", "w", encoding="utf-8").write("\n".join(txt))
print("\n".join(t for t in txt if t.startswith("LOO")))
for n in ("ID3", "C4.5", "CART"):
    s = saida[n]
    print(n, s["n_regras"], round(s["media_conds"], 2), s["min_cobertura"], s["regras_cobertura1"])
