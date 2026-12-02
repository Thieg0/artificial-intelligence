"""Questões 3 e 4 — IBM HR Analytics Employee Attrition & Performance.

Q3: árvore de decisão (scikit-learn) + regras + métricas (acurácia, precision, recall, F1).
Q4: algoritmo PRISM (implementado aqui) + regras + métricas.

Classe positiva = Attrition 'Yes' (funcionário que saiu). A base é desbalanceada
(~16% Yes), então a acurácia sozinha engana: um classificador que sempre diz 'No'
acerta ~84%. Por isso se reportam também precision/recall/F1 da classe 'Yes'.
"""
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_score, recall_score)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, cross_validate, train_test_split
from sklearn.tree import DecisionTreeClassifier, plot_tree

SEED = 42
os.makedirs("resultados", exist_ok=True)
df = pd.read_csv("dados/ibm_hr_attrition.csv")
df = df.drop(columns=["EmployeeCount", "Over18", "StandardHours", "EmployeeNumber"])  # constantes / id
y = (df.pop("Attrition") == "Yes").astype(int)
cat_cols = [c for c in df.columns if not pd.api.types.is_numeric_dtype(df[c])]
num_cols = [c for c in df.columns if c not in cat_cols]

Xtr_raw, Xte_raw, ytr, yte = train_test_split(df, y, test_size=0.30, stratify=y, random_state=SEED)


def metricas(y_true, y_pred):
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    return {
        "acuracia": accuracy_score(y_true, y_pred),
        "precision": precision_score(y_true, y_pred, zero_division=0),
        "recall": recall_score(y_true, y_pred, zero_division=0),
        "f1": f1_score(y_true, y_pred, zero_division=0),
        "matriz": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


resultado = {
    "n": int(len(df)), "n_atributos": int(df.shape[1]),
    "balanco": {"No": int((y == 0).sum()), "Yes": int((y == 1).sum())},
    "treino": int(len(ytr)), "teste": int(len(yte)),
    "baseline_acuracia_sempre_No": float((yte == 0).mean()),
}

# =============================================================================
# Q3 — Árvore de decisão
# =============================================================================
def dummies(X):
    return pd.get_dummies(X, columns=cat_cols, prefix_sep="=", dtype=int)


Xtr = dummies(Xtr_raw)
Xte = dummies(Xte_raw).reindex(columns=Xtr.columns, fill_value=0)
nomes = list(Xtr.columns)

grade = {
    "criterion": ["gini", "entropy"],
    "max_depth": [3, 4, 5, 6],
    "min_samples_leaf": [5, 10, 20],
    "class_weight": [None, "balanced"],
}
gs = GridSearchCV(DecisionTreeClassifier(random_state=SEED), grade, scoring="f1",
                  cv=StratifiedKFold(5, shuffle=True, random_state=SEED), n_jobs=-1)
gs.fit(Xtr, ytr)
arv = gs.best_estimator_
pred = arv.predict(Xte)
resultado["q3"] = {
    "melhores_parametros": gs.best_params_,
    "f1_cv_treino": float(gs.best_score_),
    "teste": metricas(yte, pred),
    "treino_metricas": metricas(ytr, arv.predict(Xtr)),
    "profundidade": int(arv.get_depth()), "folhas": int(arv.get_n_leaves()),
}
# validação cruzada 5-fold na base completa (mais estável que um único split)
Xall = dummies(df)
cvr = cross_validate(DecisionTreeClassifier(random_state=SEED, **gs.best_params_), Xall, y,
                     cv=StratifiedKFold(5, shuffle=True, random_state=SEED),
                     scoring=["accuracy", "precision", "recall", "f1"])
resultado["q3"]["cv5_base_toda"] = {k.replace("test_", ""): [float(v.mean()), float(v.std())]
                                    for k, v in cvr.items() if k.startswith("test_")}

imp = sorted(zip(nomes, arv.feature_importances_), key=lambda t: -t[1])[:8]
resultado["q3"]["importancias"] = [(n, float(v)) for n, v in imp if v > 0]


def regras_arvore(clf, nomes, X, y):
    """Regras da árvore. As contagens por folha são recalculadas sobre o treino
    (valores brutos): com class_weight='balanced', tree_.value guarda contagens
    ponderadas e não serve para reportar quantos exemplos reais cada regra cobre."""
    t = clf.tree_
    out = []
    folha = clf.apply(X)
    n_yes = {f: int(((folha == f) & (y.values == 1)).sum()) for f in set(folha)}
    n_tot = {f: int((folha == f).sum()) for f in set(folha)}

    def rec(no, conds):
        if t.children_left[no] == -1:
            v = t.value[no][0]
            cls = "Yes" if v[1] > v[0] else "No"   # decisão do modelo (já considera os pesos)
            out.append({"conds": conds, "classe": cls, "n": n_tot[no], "yes": n_yes[no],
                        "no": n_tot[no] - n_yes[no], "p_yes": n_yes[no] / n_tot[no]})
            return
        f = nomes[t.feature[no]]
        th = t.threshold[no]
        if "=" in f:
            col, val = f.split("=", 1)
            esq, dire = f"{col} ≠ {val}", f"{col} = {val}"
        else:
            esq, dire = f"{f} ≤ {th:.1f}", f"{f} > {th:.1f}"
        rec(t.children_left[no], conds + [esq])
        rec(t.children_right[no], conds + [dire])

    rec(0, [])
    return out


resultado["q3"]["regras"] = regras_arvore(arv, nomes, Xtr, ytr)
from figuras import desenhar_sklearn
desenhar_sklearn(arv, nomes, Xtr, ytr, "resultados/q3_arvore.png",
                 "Árvore de decisão (scikit-learn) — IBM HR Attrition, conjunto de treino",
                 {0: "No (fica)", 1: "Yes (sai)"}, atributos_dummy=cat_cols, sep="=",
                 cores={"No (fica)": "#c8e6c9", "Yes (sai)": "#f4c7c3"})

# =============================================================================
# Q4 — PRISM
# =============================================================================
BINS = 4


def discretiza(Xtr, Xte, num_cols, bins=BINS):
    """Discretização por quantis, com cortes calculados SÓ no treino (sem vazamento)."""
    Dtr, Dte = Xtr.copy(), Xte.copy()
    for c in num_cols:
        if Xtr[c].nunique() <= 6:        # já é praticamente categórica (ex.: escalas 1-4)
            Dtr[c] = Xtr[c].astype(str)
            Dte[c] = Xte[c].astype(str)
            continue
        cortes = np.unique(np.quantile(Xtr[c], np.linspace(0, 1, bins + 1)[1:-1]))
        rot = []
        lim = [-np.inf] + list(cortes) + [np.inf]
        for i in range(len(lim) - 1):
            lo, hi = lim[i], lim[i + 1]
            if np.isinf(lo):
                rot.append(f"≤{hi:g}")
            elif np.isinf(hi):
                rot.append(f">{lo:g}")
            else:
                rot.append(f"({lo:g}, {hi:g}]")
        Dtr[c] = pd.cut(Xtr[c], lim, labels=rot).astype(str)
        Dte[c] = pd.cut(Xte[c], lim, labels=rot).astype(str)
    return Dtr, Dte


Dtr, Dte = discretiza(Xtr_raw, Xte_raw, num_cols)
attrs = list(Dtr.columns)


def prism(D, y, classe_alvo, min_cobertura=1):
    """PRISM (Cendrowska, 1987). Para a classe alvo, aprende regras por cobertura:
    parte de uma regra vazia e acrescenta o par atributo=valor com maior p/t
    (desempate: maior p) até p/t = 1 ou acabarem os atributos; remove os exemplos
    cobertos e repete até cobrir toda a classe."""
    idx = np.arange(len(D))
    restantes = np.ones(len(D), dtype=bool)
    ypos = (y.values == classe_alvo)
    colunas = {a: D[a].values for a in attrs}
    regras = []
    while (restantes & ypos).any():
        mask = restantes.copy()
        conds = []
        usados = set()
        while True:
            p, t = (mask & ypos).sum(), mask.sum()
            if p == t or len(usados) == len(attrs):
                break
            melhor = None
            for a in attrs:
                if a in usados:
                    continue
                col = colunas[a]
                for v in np.unique(col[mask]):
                    m = mask & (col == v)
                    tt = m.sum()
                    pp = (m & ypos).sum()
                    if pp == 0:
                        continue
                    chave = (pp / tt, pp)
                    if melhor is None or chave > melhor[0]:
                        melhor = (chave, a, v)
            if melhor is None:
                break
            _, a, v = melhor
            conds.append((a, v))
            usados.add(a)
            mask &= (colunas[a] == v)
        cobertos = mask
        p, t = int((cobertos & ypos).sum()), int(cobertos.sum())
        if p == 0:
            break
        if p >= min_cobertura:
            regras.append({"conds": [f"{a} = {v}" for a, v in conds], "_c": conds,
                           "classe": int(classe_alvo), "p": p, "t": t,
                           "precisao_treino": p / t})
        restantes &= ~cobertos
    return regras


def aplica(regras, D, default):
    out = []
    ordem = sorted(regras, key=lambda r: (-r["precisao_treino"], -r["p"]))
    for _, row in D.iterrows():
        pred = default
        for r in ordem:
            if all(row[a] == v for a, v in r["_c"]):
                pred = r["classe"]
                break
        out.append(pred)
    return np.array(out)


resultado["q4"] = {"discretizacao": f"quantis ({BINS} faixas) para numéricos com >6 valores; demais tratados como categóricos"}
# PRISM padrão (sem poda) e variante com cobertura mínima — as regras são aprendidas só para a
# classe 'Yes'; exemplos sem regra disparada recebem a classe padrão 'No' (maioria).
for rotulo, mc in [("padrao", 1), ("cobertura_min_5", 5)]:
    regs = prism(Dtr, ytr, 1, min_cobertura=mc)
    p_tr = aplica(regs, Dtr, 0)
    p_te = aplica(regs, Dte, 0)
    resultado["q4"][rotulo] = {
        "n_regras": len(regs),
        "media_condicoes": float(np.mean([len(r["conds"]) for r in regs])) if regs else 0,
        "treino": metricas(ytr, p_tr),
        "teste": metricas(yte, p_te),
        "regras": [{k: v for k, v in r.items() if k != "_c"} for r in
                   sorted(regs, key=lambda r: (-r["p"], -r["precisao_treino"]))],
    }
    print(rotulo, len(regs), "teste:", {k: round(v, 3) for k, v in resultado["q4"][rotulo]["teste"].items() if k != "matriz"})

json.dump(resultado, open("resultados/q3_q4.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
q3 = resultado["q3"]
print("Q3 params", q3["melhores_parametros"], "folhas", q3["folhas"])
print("Q3 teste", {k: round(v, 3) for k, v in q3["teste"].items() if k != "matriz"}, q3["teste"]["matriz"])
print("Q3 cv5", {k: [round(x, 3) for x in v] for k, v in q3["cv5_base_toda"].items()})
print("baseline", resultado["baseline_acuracia_sempre_No"])
