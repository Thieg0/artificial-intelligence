"""Implementação didática de ID3, C4.5 e CART para atributos categóricos.

Cada algoritmo devolve a árvore e um 'trace' com os cálculos de cada nó
(entropia, ganho, razão de ganho, Gini), para acompanhar o processo
como se fosse feito à mão.
"""
import csv
import math
from collections import Counter
from itertools import combinations

CLASSE = "Risco"
ATRIBUTOS = ["Historia_Credito", "Divida", "Garantia", "Renda", "Tempo_Emprego", "Faixa_Etaria"]


def carregar(caminho):
    with open(caminho, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def contagem(exs):
    return Counter(e[CLASSE] for e in exs)


def entropia(exs):
    n = len(exs)
    return -sum((c / n) * math.log2(c / n) for c in contagem(exs).values())


def gini(exs):
    n = len(exs)
    return 1 - sum((c / n) ** 2 for c in contagem(exs).values())


def particiona(exs, attr):
    p = {}
    for e in exs:
        p.setdefault(e[attr], []).append(e)
    return p


def ganho(exs, attr):
    n = len(exs)
    resto = sum(len(s) / n * entropia(s) for s in particiona(exs, attr).values())
    return entropia(exs) - resto


def split_info(exs, attr):
    n = len(exs)
    return -sum((len(s) / n) * math.log2(len(s) / n) for s in particiona(exs, attr).values())


def majoritaria(exs):
    c = contagem(exs)
    m = max(c.values())
    # desempate: ordem alfabética para ser determinístico
    return sorted(k for k, v in c.items() if v == m)[0]


class No:
    def __init__(self, exs, caminho=""):
        self.n = len(exs)
        self.dist = dict(sorted(contagem(exs).items()))
        self.classe = majoritaria(exs)
        self.attr = None       # atributo testado (None = folha)
        self.filhos = {}       # rótulo da aresta -> No
        self.caminho = caminho


# ----------------------------------------------------------------------------
# ID3 e C4.5 (divisão multivalorada)
# ----------------------------------------------------------------------------
def construir_multi(exs, attrs, criterio, trace, profund=0, caminho="raiz"):
    no = No(exs, caminho)
    if len(set(e[CLASSE] for e in exs)) == 1 or not attrs:
        return no
    linhas = []
    for a in attrs:
        g = ganho(exs, a)
        si = split_info(exs, a)
        gr = g / si if si > 0 else 0.0
        linhas.append((a, g, si, gr))
    if criterio == "id3":
        escolhido = max(linhas, key=lambda t: (round(t[1], 10), -attrs.index(t[0])))[0]
        regra = "maior Ganho"
    else:
        media = sum(t[1] for t in linhas) / len(linhas)
        cand = [t for t in linhas if t[1] >= media - 1e-12]
        escolhido = max(cand, key=lambda t: (round(t[3], 10), -attrs.index(t[0])))[0]
        regra = f"Ganho >= média ({media:.4f}) e maior Razão de Ganho"
    trace.append({
        "caminho": caminho, "n": len(exs), "dist": no.dist, "entropia": entropia(exs),
        "tabela": linhas, "escolhido": escolhido, "regra": regra,
    })
    if max(t[1] for t in linhas) < 1e-12:
        return no
    no.attr = escolhido
    resto = [a for a in attrs if a != escolhido]
    for v, sub in sorted(particiona(exs, escolhido).items()):
        no.filhos[v] = construir_multi(sub, resto, criterio, trace, profund + 1,
                                       f"{caminho} > {escolhido}={v}")
    return no


def id3(exs, attrs=ATRIBUTOS):
    trace = []
    return construir_multi(exs, list(attrs), "id3", trace), trace


def c45(exs, attrs=ATRIBUTOS):
    trace = []
    return construir_multi(exs, list(attrs), "c45", trace), trace


# ----------------------------------------------------------------------------
# CART (divisão binária, índice de Gini)
# ----------------------------------------------------------------------------
def binarios(valores):
    """Todas as partições binárias (A, complemento) de um conjunto de valores."""
    vs = sorted(valores)
    res = []
    if len(vs) < 2:
        return res
    ref = vs[0]
    resto = vs[1:]
    for r in range(0, len(resto)):
        for comb in combinations(resto, r):
            esq = tuple(sorted((ref,) + comb))
            dir_ = tuple(v for v in vs if v not in esq)
            if dir_:
                res.append((esq, dir_))
    return res


def construir_cart(exs, attrs, trace, caminho="raiz"):
    no = No(exs, caminho)
    if len(set(e[CLASSE] for e in exs)) == 1:
        return no
    cand = []
    for a in attrs:
        vals = set(e[a] for e in exs)
        for esq, dir_ in binarios(vals):
            se = [e for e in exs if e[a] in esq]
            sd = [e for e in exs if e[a] in dir_]
            g = len(se) / len(exs) * gini(se) + len(sd) / len(exs) * gini(sd)
            cand.append((a, esq, dir_, g))
    if not cand:
        return no
    melhor = min(cand, key=lambda t: (round(t[3], 10), attrs.index(t[0])))
    trace.append({"caminho": caminho, "n": len(exs), "dist": no.dist, "gini": gini(exs),
                  "cand": cand, "escolhido": melhor})
    a, esq, dir_, g = melhor
    if gini(exs) - g < 1e-12:
        return no
    no.attr = a
    se = [e for e in exs if e[a] in esq]
    sd = [e for e in exs if e[a] in dir_]
    no.filhos[("in", esq)] = construir_cart(se, attrs, trace, f"{caminho} > {a} em {{{', '.join(esq)}}}")
    no.filhos[("out", dir_)] = construir_cart(sd, attrs, trace, f"{caminho} > {a} em {{{', '.join(dir_)}}}")
    return no


def cart(exs, attrs=ATRIBUTOS):
    trace = []
    return construir_cart(exs, list(attrs), trace), trace


# ----------------------------------------------------------------------------
# Utilidades: impressão, regras, predição
# ----------------------------------------------------------------------------
def rotulo(k):
    if isinstance(k, tuple):
        return "{" + ", ".join(k[1]) + "}"
    return k


def texto_arvore(no, ident=""):
    linhas = []
    if no.attr is None:
        return [f"{ident}=> {no.classe}  {no.dist}"]
    linhas.append(f"{ident}[{no.attr}?]  n={no.n} {no.dist}")
    for k, f in no.filhos.items():
        if isinstance(k, tuple):
            seta = f"{ident}  {no.attr} {'∈' if k[0] == 'in' else '∈'} {rotulo(k)}:"
        else:
            seta = f"{ident}  {no.attr} = {k}:"
        linhas.append(seta)
        linhas.extend(texto_arvore(f, ident + "    "))
    return linhas


def regras(no, restr=None):
    """Extrai as regras (caminhos raiz->folha), fundindo condições repetidas
    sobre o mesmo atributo (ex.: Renda ∈ {A,B} E Renda = A  ->  Renda = A)."""
    restr = restr or {}
    if no.attr is None:
        conds = []
        for a, vs in restr.items():
            conds.append(f"{a} = {vs[0]}" if len(vs) == 1 else f"{a} ∈ {{{', '.join(vs)}}}")
        return [(conds, no.classe, no.n, no.dist)]
    res = []
    for k, f in no.filhos.items():
        vs = tuple(k[1]) if isinstance(k, tuple) else (k,)
        novo = dict(restr)
        if no.attr in novo:
            vs = tuple(v for v in novo[no.attr] if v in vs)
        novo[no.attr] = vs
        res.extend(regras(f, novo))
    return res


def texto_regras(no):
    out = []
    for i, (c, cl, n, dist) in enumerate(regras(no), 1):
        out.append(f"R{i}: SE {' E '.join(c)} ENTÃO Risco = {cl}   (cobre {n}: {dist})")
    return out


def prever(no, ex):
    while no.attr is not None:
        seguiu = False
        for k, f in no.filhos.items():
            if isinstance(k, tuple):
                if (k[0] == "in" and ex[no.attr] in k[1]) or (k[0] == "out" and ex[no.attr] in k[1]):
                    no = f
                    seguiu = True
                    break
            elif k == ex[no.attr]:
                no = f
                seguiu = True
                break
        if not seguiu:
            return no.classe
    return no.classe


def profundidade(no):
    return 0 if no.attr is None else 1 + max(profundidade(f) for f in no.filhos.values())


def n_folhas(no):
    return 1 if no.attr is None else sum(n_folhas(f) for f in no.filhos.values())


if __name__ == "__main__":
    dados = carregar("dados/q1_base_ampliada.csv")
    for nome, fn in [("ID3", id3), ("C4.5", c45), ("CART", cart)]:
        arv, tr = fn(dados)
        print("=" * 70, nome)
        print("\n".join(texto_arvore(arv)))
        print("\n".join(texto_regras(arv)))
        acc = sum(prever(arv, e) == e[CLASSE] for e in dados) / len(dados)
        print(f"folhas={n_folhas(arv)} prof={profundidade(arv)} acc_treino={acc:.3f}")
