"""Desenha as árvores da questão 1 (ID3, C4.5, CART) como figuras PNG."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from arvores import carregar, id3, c45, cart, rotulo

BONITO = {"Historia_Credito": "História de Crédito", "Divida": "Dívida", "Faixa_Etaria": "Faixa Etária",
          "Tempo_Emprego": "Tempo de Emprego", "Renda": "Renda", "Garantia": "Garantia"}


def _esc(t):
    """Escapa $ (matplotlib interpreta $...$ como fórmula) e quebra rótulos longos."""
    t = t.replace("$", r"\$")
    return t.replace(", ", ",\n") if len(t) > 14 else t


COR = {"Alto": "#f4c7c3", "Moderado": "#fde8b0", "Baixo": "#c8e6c9"}
BORDA = {"Alto": "#b3261e", "Moderado": "#9a6700", "Baixo": "#1b6b3a"}


def _layout(no, prof=0, estado=None):
    estado = estado if estado is not None else {"x": 0}
    pos = {}
    if no.attr is None:
        pos[id(no)] = (estado["x"], -prof)
        estado["x"] += 1
        return pos, estado
    xs = []
    for f in no.filhos.values():
        p, estado = _layout(f, prof + 1, estado)
        pos.update(p)
        xs.append(p[id(f)][0])
    pos[id(no)] = (sum(xs) / len(xs), -prof)
    return pos, estado


def desenhar(no, titulo, caminho):
    pos, est = _layout(no)
    folhas = est["x"]
    prof = max(-y for _, y in pos.values())
    fig, ax = plt.subplots(figsize=(max(8, folhas * 1.75), 1.7 * (prof + 1) + 0.6))

    def rec(n):
        x, y = pos[id(n)]
        if n.attr is None:
            ax.text(x, y, f"{n.classe}\n(n={n.n})", ha="center", va="center", fontsize=8.5,
                    bbox=dict(boxstyle="round,pad=0.35", fc=COR[n.classe], ec=BORDA[n.classe], lw=1.2))
            return
        ax.text(x, y, BONITO.get(n.attr, n.attr), ha="center", va="center", fontsize=9, fontweight="bold",
                bbox=dict(boxstyle="round,pad=0.35", fc="#e8eef7", ec="#3a5a8c", lw=1.2))
        for k, f in n.filhos.items():
            fx, fy = pos[id(f)]
            ax.plot([x, fx], [y - 0.13, fy + 0.2], color="#777", lw=1, zorder=0)
            lab = _esc(rotulo(k))
            ax.text(x + (fx - x) * 0.55, y + (fy - y) * 0.5 + 0.02, lab, ha="center", va="center", fontsize=7.5,
                    bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none"))
            rec(f)

    rec(no)
    ax.set_xlim(-0.6, folhas - 0.4)
    ax.set_ylim(-prof - 0.5, 0.45)
    ax.axis("off")
    ax.set_title(titulo, fontsize=10.5)
    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    import os
    os.makedirs("resultados", exist_ok=True)
    dados = carregar("dados/q1_base_ampliada.csv")
    for nome, fn in [("ID3", id3), ("C4.5", c45), ("CART", cart)]:
        arv, _ = fn(dados)
        desenhar(arv, f"Árvore {nome} — base ampliada (30 exemplos)",
                 f"resultados/q1_arvore_{nome.replace('.', '')}.png")
    print("ok")


# ---------------------------------------------------------------------------
# Árvores do scikit-learn (questões 2 e 3) desenhadas com o mesmo estilo
# ---------------------------------------------------------------------------
def desenhar_sklearn(clf, nomes, X, y, caminho, titulo, nomes_classes, atributos_dummy=None,
                     sep="_", cores=None):
    """Desenha uma DecisionTreeClassifier. `atributos_dummy`: nomes de atributos categóricos
    (para reconhecer colunas one-hot 'Atributo<sep>Valor')."""
    import numpy as np
    t = clf.tree_
    folha = clf.apply(X)
    yv = np.asarray(y)
    cores = cores or {}

    def rot_feature(f, th):
        for a in (atributos_dummy or []):
            if f.startswith(a + sep):
                return f"{a.replace('_', ' ')} = {f[len(a) + 1:]}?", "não", "sim"
        return f"{f} ≤ {th:.1f}?", "sim", "não"

    estado = {"x": 0}
    nos = {}

    def rec(i, prof):
        if t.children_left[i] == -1:
            x = estado["x"]; estado["x"] += 1
            idx = folha == i
            cont = {c: int((idx & (yv == c)).sum()) for c in sorted(set(yv.tolist()))}
            cls = clf.classes_[int(np.argmax(t.value[i][0]))]
            nos[i] = {"x": x, "y": -prof, "folha": True, "classe": cls, "n": int(idx.sum()), "cont": cont}
            return x
        xe = rec(t.children_left[i], prof + 1)
        xd = rec(t.children_right[i], prof + 1)
        txt, le, ld = rot_feature(nomes[t.feature[i]], t.threshold[i])
        nos[i] = {"x": (xe + xd) / 2, "y": -prof, "folha": False, "txt": txt, "l": (t.children_left[i], le),
                  "r": (t.children_right[i], ld)}
        return nos[i]["x"]

    rec(0, 0)
    folhas = estado["x"]
    prof = max(-n["y"] for n in nos.values())
    fig, ax = plt.subplots(figsize=(max(8, folhas * 2.6), 1.9 * (prof + 1) + 0.6))
    for i, n in nos.items():
        if n["folha"]:
            nomec = nomes_classes.get(n["classe"], str(n["classe"]))
            cont = " / ".join(f"{v} {str(nomes_classes.get(k, k)).split()[0]}" for k, v in n["cont"].items())
            cor = cores.get(nomec, "#e8eef7")
            ax.text(n["x"], n["y"], f"{nomec}\nn={n['n']}\n({cont})", ha="center", va="center", fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.35", fc=cor, ec="#444", lw=1.1))
        else:
            ax.text(n["x"], n["y"], _esc(n["txt"]).replace(",\n", ", "), ha="center", va="center", fontsize=8.5,
                    fontweight="bold", bbox=dict(boxstyle="round,pad=0.35", fc="#e8eef7", ec="#3a5a8c", lw=1.2))
            for (j, lab) in (n["l"], n["r"]):
                m = nos[j]
                ax.plot([n["x"], m["x"]], [n["y"] - 0.15, m["y"] + 0.22], color="#777", lw=1, zorder=0)
                ax.text(n["x"] + (m["x"] - n["x"]) * 0.5, n["y"] + (m["y"] - n["y"]) * 0.5 + 0.02, lab, ha="center",
                        va="center", fontsize=7.5, bbox=dict(boxstyle="round,pad=0.12", fc="white", ec="none"))
    ax.set_xlim(-0.7, folhas - 0.3)
    ax.set_ylim(-prof - 0.55, 0.5)
    ax.axis("off")
    ax.set_title(titulo, fontsize=10.5)
    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(fig)


def desenhar_arquitetura(caminho):
    fig, ax = plt.subplots(figsize=(8.6, 6.0))
    ax.set_xlim(0, 10); ax.set_ylim(0, 7); ax.axis("off")

    def caixa(x, y, w, h, titulo, sub="", cor="#e8eef7", borda="#3a5a8c"):
        ax.add_patch(plt.Rectangle((x, y), w, h, fc=cor, ec=borda, lw=1.4, zorder=2))
        ax.text(x + w / 2, y + h * (0.62 if sub else 0.5), titulo, ha="center", va="center", fontsize=9.5, fontweight="bold", zorder=3)
        if sub:
            ax.text(x + w / 2, y + h * 0.28, sub, ha="center", va="center", fontsize=7.5, zorder=3, color="#333")

    def seta(x1, y1, x2, y2, dupla=False):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1), arrowprops=dict(arrowstyle="<->" if dupla else "->", lw=1.3, color="#444"), zorder=1)

    caixa(3.5, 6.0, 3.0, 0.8, "USUÁRIO", cor="#f2f2f2", borda="#666")
    caixa(3.0, 4.6, 4.0, 0.95, "INTERFACE", "diálogo em linguagem natural · web\ninterface_nl.py · dialogo.py · app.py", cor="#e3f3f1", borda="#0b6e66")
    caixa(0.2, 2.7, 4.2, 1.2, "ENGENHO DE INFERÊNCIA", "frente · trás · misto\nresolução de conflitos · refração\nmotor_inferencia.py", cor="#fde8b0", borda="#9a6700")
    caixa(5.6, 2.7, 4.2, 1.2, "EXPLICAÇÃO", "POR QUÊ? · COMO? · POR QUE NÃO?\ntrilha de inferência\nexplicacao.py", cor="#f4c7c3", borda="#b3261e")
    caixa(0.2, 0.9, 4.2, 1.2, "BASE DE CONHECIMENTO", "FATOS · REGRAS SE…ENTÃO…\nmetadados dos atributos (JSON)\nbase_conhecimento.py · bases/*.json", cor="#c8e6c9", borda="#1b6b3a")
    caixa(5.6, 0.9, 4.2, 1.2, "EDITOR DA BASE", "criar · editar · excluir regras e fatos\nvalidação · importar/exportar\naba Editor · /api/bases", cor="#e8eef7", borda="#3a5a8c")
    seta(5.0, 6.0, 5.0, 5.55, True)
    seta(4.2, 4.6, 2.6, 3.9, True)
    seta(5.8, 4.6, 7.6, 3.9, True)
    seta(4.4, 3.3, 5.6, 3.3, True)
    seta(2.3, 2.7, 2.3, 2.1, True)
    seta(5.6, 1.5, 4.4, 1.5, False)
    ax.set_title("Arquitetura do shell (genérico: sem conhecimento de domínio)", fontsize=10.5)
    fig.savefig(caminho, dpi=150, bbox_inches="tight")
    plt.close(fig)
