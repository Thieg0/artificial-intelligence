"""Questão 2: ID3, C4.5 e CART com implementações de biblioteca (scikit-learn)
e comparação com as implementações próprias de arvores.py.

Observação metodológica: o scikit-learn implementa uma versão otimizada do CART
(divisões binárias). Ele NÃO tem ID3 nem C4.5 "puros" (divisão multivalorada,
razão de ganho). O que se consegue com a biblioteca é:
  - criterion='gini'    -> CART
  - criterion='entropy' -> árvore binária guiada por ganho de informação
                           (aproximação de ID3/C4.5, sobre atributos one-hot)
Por isso as versões multivaloradas fiéis de ID3 e C4.5 vêm de arvores.py.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from sklearn.model_selection import LeaveOneOut, cross_val_score
from sklearn.tree import DecisionTreeClassifier, export_text, plot_tree

os.makedirs("resultados", exist_ok=True)
df = pd.read_csv("dados/q1_base_ampliada.csv")
attrs = ["Historia_Credito", "Divida", "Garantia", "Renda", "Tempo_Emprego", "Faixa_Etaria"]
X = pd.get_dummies(df[attrs]).astype(int)
y = df["Risco"]
nomes = list(X.columns)


def regras_sklearn(clf, nomes, classes):
    t = clf.tree_
    saida = []

    def rec(no, conds):
        if t.children_left[no] == -1:
            cont = t.value[no][0]
            cls = classes[cont.argmax()]
            saida.append((conds, cls, int(t.n_node_samples[no])))
            return
        f = nomes[t.feature[no]]
        attr, val = f.split("_", 1) if f.split("_", 1)[0] in attrs else (f, "")
        # nomes tipo 'Renda_Acima de $35k' (get_dummies); atributos com '_' no nome:
        for a in attrs:
            if f.startswith(a + "_"):
                attr, val = a, f[len(a) + 1:]
        rec(t.children_left[no], conds + [f"{attr} ≠ {val}"])
        rec(t.children_right[no], conds + [f"{attr} = {val}"])

    rec(0, [])
    return saida


resultado = {}
for rotulo, crit in [("CART (gini)", "gini"), ("Ganho de informação (entropy)", "entropy")]:
    clf = DecisionTreeClassifier(criterion=crit, random_state=0).fit(X, y)
    loo = cross_val_score(DecisionTreeClassifier(criterion=crit, random_state=0), X, y, cv=LeaveOneOut()).mean()
    rs = regras_sklearn(clf, nomes, list(clf.classes_))
    resultado[rotulo] = {
        "criterio": crit,
        "acc_treino": float(clf.score(X, y)),
        "loo": float(loo),
        "folhas": int(clf.get_n_leaves()),
        "profundidade": int(clf.get_depth()),
        "texto": export_text(clf, feature_names=nomes),
        "regras": [{"conds": c, "classe": cl, "n": n} for c, cl, n in rs],
    }
    from figuras import desenhar_sklearn, COR
    desenhar_sklearn(clf, nomes, X, y, f"resultados/q2_{crit}.png", f"scikit-learn — {rotulo}",
                     {c: c for c in clf.classes_}, atributos_dummy=attrs, sep="_", cores=COR)

json.dump(resultado, open("resultados/q2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for k, v in resultado.items():
    print(k, v["acc_treino"], round(v["loo"], 3), v["folhas"], v["profundidade"])
    for r in v["regras"]:
        print("  SE", " E ".join(r["conds"]), "ENTÃO", r["classe"], r["n"])
