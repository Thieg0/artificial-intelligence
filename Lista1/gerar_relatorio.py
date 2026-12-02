"""Gera o relatório PDF da Lista 1 de IA a partir dos resultados em resultados/*.json."""
import json
import math
import textwrap
from xml.sax.saxutils import escape as esc

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle, XPreformatted)

import arvores as A

F = "/usr/share/fonts/truetype/dejavu/"
pdfmetrics.registerFont(TTFont("DV", F + "DejaVuSans.ttf"))
pdfmetrics.registerFont(TTFont("DV-B", F + "DejaVuSans-Bold.ttf"))
pdfmetrics.registerFont(TTFont("DV-I", F + "DejaVuSans-Oblique.ttf"))
pdfmetrics.registerFont(TTFont("DV-M", F + "DejaVuSansMono.ttf"))
pdfmetrics.registerFontFamily("DV", normal="DV", bold="DV-B", italic="DV-I", boldItalic="DV-B")

AZUL = colors.HexColor("#0b3d6e")
CINZA = colors.HexColor("#f1f3f6")
BORDA = colors.HexColor("#c9cfd8")
DEST = colors.HexColor("#e3f3f1")

S = {
    "corpo": ParagraphStyle("corpo", fontName="DV", fontSize=9.2, leading=13.2, alignment=TA_JUSTIFY, spaceAfter=5),
    "h1": ParagraphStyle("h1", fontName="DV-B", fontSize=15, leading=19, textColor=AZUL, spaceBefore=4, spaceAfter=8),
    "h2": ParagraphStyle("h2", fontName="DV-B", fontSize=11, leading=15, textColor=AZUL, spaceBefore=9, spaceAfter=4),
    "h3": ParagraphStyle("h3", fontName="DV-B", fontSize=9.5, leading=13, spaceBefore=6, spaceAfter=3),
    "leg": ParagraphStyle("leg", fontName="DV-I", fontSize=8, leading=11, textColor=colors.HexColor("#555"), spaceAfter=7),
    "cel": ParagraphStyle("cel", fontName="DV", fontSize=7.8, leading=10.2),
    "celb": ParagraphStyle("celb", fontName="DV-B", fontSize=7.8, leading=10.2),
    "celm": ParagraphStyle("celm", fontName="DV-M", fontSize=7.2, leading=9.6),
    "nota": ParagraphStyle("nota", fontName="DV", fontSize=8.4, leading=12, backColor=DEST, borderPadding=(5, 6, 5, 6),
                           spaceBefore=4, spaceAfter=9, alignment=TA_JUSTIFY),
    "cod": ParagraphStyle("cod", fontName="DV-M", fontSize=6.9, leading=8.9, backColor=CINZA, borderPadding=4,
                          spaceAfter=8),
    "capa": ParagraphStyle("capa", fontName="DV-B", fontSize=22, leading=27, textColor=AZUL, spaceAfter=6),
}
LARG = A4[0] - 4 * cm


def P(t, e="corpo"):
    return Paragraph(t, S[e])


def C(t, e="cel"):
    return Paragraph(esc(str(t)), S[e])


def tabela(linhas, larg, cab=True, zebra=True, extra=None, estilo="cel"):
    dados = []
    for i, l in enumerate(linhas):
        dados.append([c if not isinstance(c, str) else C(c, "celb" if (cab and i == 0) else estilo) for c in l])
    t = Table(dados, colWidths=larg, repeatRows=1 if cab else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, BORDA), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
          ("TOPPADDING", (0, 0), (-1, -1), 2.5), ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
          ("LEFTPADDING", (0, 0), (-1, -1), 4), ("RIGHTPADDING", (0, 0), (-1, -1), 4)]
    if cab:
        st += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dbe6f3"))]
    if zebra:
        for i in range(1 if cab else 0, len(dados)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#f7f8fa")))
    t.setStyle(TableStyle(st + (extra or [])))
    return t


def img(caminho, largura=LARG):
    from PIL import Image as PI
    w, h = PI.open(caminho).size
    return Image(caminho, width=largura, height=largura * h / w)


def f4(x):
    return f"{x:.4f}".replace(".", ",")


def f3(x):
    return f"{x:.3f}".replace(".", ",")


def pct(x):
    return f"{100 * x:.1f}%".replace(".", ",")


def codigo(txt, larg=108):
    linhas = []
    for l in txt.split("\n"):
        linhas += textwrap.wrap(l, larg, subsequent_indent="    ", replace_whitespace=False) or [""]
    return XPreformatted(esc("\n".join(linhas)), S["cod"])


# ------------------------------------------------------------------------------------ dados
q1 = json.load(open("resultados/q1.json", encoding="utf-8"))
q2 = json.load(open("resultados/q2.json", encoding="utf-8"))
q34 = json.load(open("resultados/q3_q4.json", encoding="utf-8"))
q5 = json.load(open("resultados/q5_experimentos.json", encoding="utf-8"))
mc = json.load(open("resultados/q5_montecarlo.json", encoding="utf-8"))
dados = A.carregar("dados/q1_base_ampliada.csv")
q3, q4 = q34["q3"], q34["q4"]

hist = []


def pagina(canvas, doc):
    canvas.saveState()
    canvas.setFont("DV", 7.5)
    canvas.setFillColor(colors.HexColor("#666"))
    canvas.drawString(2 * cm, 1.2 * cm, "Lista 1 de IA — 2026.2 — Prof. Evandro Costa")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"página {doc.page}")
    canvas.restoreState()


H = []

# ================================================================================ CAPA / RESUMO
H += [Spacer(1, 1.2 * cm), P("Lista 1 — Inteligência Artificial", "capa"),
      P("Árvores de decisão (ID3, C4.5, CART), geração de regras (PRISM) e shell para sistemas baseados em conhecimento",
        "h2"),
      P("Disciplina de Inteligência Artificial · 2026.2 · Prof. Evandro Costa", "corpo"),
      P("Aluno(a): ______________________________________ &nbsp;&nbsp; Matrícula: ______________", "corpo"),
      Spacer(1, 0.4 * cm)]
H.append(P("Resumo do que foi feito e dos principais resultados", "h2"))
H.append(tabela([
    ["Questão", "O que foi entregue", "Resultado-chave"],
    ["1 (1,5)", "Base ampliada (6 atributos, 30 exemplos), 3 árvores com cálculos passo a passo, 3 bases de regras e comparação.",
     f"ID3: {q1['ID3']['n_regras']} regras · C4.5: {q1['C4.5']['n_regras']} · CART: {q1['CART']['n_regras']}. Escolhida: C4.5."],
    ["2 (1,5)", "ID3/C4.5/CART com scikit-learn (CART e ganho de informação) e com implementação própria (multivalorada).",
     f"sklearn-CART: {q2['CART (gini)']['folhas']} folhas, LOO {pct(q2['CART (gini)']['loo'])}."],
    ["3 (1,5)", "Árvore de decisão no IBM HR Attrition (Kaggle), regras e métricas.",
     f"Teste: acurácia {pct(q3['teste']['acuracia'])}, precision {f3(q3['teste']['precision'])}, recall {f3(q3['teste']['recall'])}, F1 {f3(q3['teste']['f1'])}."],
    ["4 (1,5)", "PRISM implementado do zero na mesma base, com regras e métricas.",
     f"PRISM puro: {q4['padrao']['n_regras']} regras, F1 {f3(q4['padrao']['teste']['f1'])} no teste (sobreajuste)."],
    ["5 (4,0)", "Shell genérico: editor de base, engenho (frente/trás/misto), explicação (Por quê?/Como?) e interface web com diálogo.",
     "56 testes automatizados; 3 bases de exemplo; interface verificada em navegador."],
], [1.6 * cm, 8.4 * cm, 7 * cm]))
H.append(Spacer(1, 6))
H.append(P("<b>Observações de honestidade metodológica.</b> (i) Os cálculos da questão 1 foram feitos por um programa que "
           "executa exatamente as fórmulas de ID3/C4.5/CART e imprime cada passo; o relatório mostra as fórmulas e as contas do nó "
           "raiz para conferência manual. (ii) Os 16 exemplos novos e os 2 atributos novos são <b>fictícios</b>, criados para o "
           "exercício. (iii) Na questão 3, a acurácia (72,3%) fica abaixo da de um classificador que sempre responde “não sai” "
           f"({pct(q34['baseline_acuracia_sempre_No'])}); isso é esperado em base desbalanceada e por isso a avaliação se apoia em precision/recall/F1 da classe "
           "“sai”. (iv) O scikit-learn não traz ID3 nem C4.5 “puros”; a questão 2 explicita o que a biblioteca de fato faz.", "nota"))
H.append(P("Arquivos entregues", "h3"))
H.append(tabela([
    ["Arquivo / pasta", "Conteúdo"],
    ["relatorio_lista1_IA.pdf", "este relatório"],
    ["arvores.py · q1_resultados.py · figuras.py", "ID3, C4.5, CART implementados; cálculos e figuras da questão 1"],
    ["q2_sklearn.py", "questão 2 (scikit-learn)"],
    ["q3_q4_hr.py", "questões 3 e 4 (árvore e PRISM no IBM HR)"],
    ["dados/", "base ampliada (CSV e ARFF para Weka) e IBM HR Attrition"],
    ["resultados/", "JSON, figuras e regras PRISM completas (CSV)"],
    ["shell_sbc/", "questão 5: código, bases de exemplo, testes, README"],
], [6.3 * cm, 10.7 * cm]))
H.append(PageBreak())

# ================================================================================ QUESTÃO 1
H.append(P("Questão 1 — Base ampliada e árvores ID3, C4.5 e CART", "h1"))
H.append(P("1.1 Base de dados ampliada (item i)", "h2"))
H.append(P("A tabela original (Luger) tem 14 exemplos e 4 atributos (História de crédito, Dívida, Garantia, Renda) e 3 classes de "
           "Risco. Foram acrescentados <b>2 atributos</b> — <b>Tempo_Emprego</b> (Curto, Médio, Longo) e <b>Faixa_Etaria</b> "
           "(Jovem, Adulto, Maduro) — e <b>16 exemplos</b> (E15–E30): 6 de risco Moderado, 4 de Alto e 6 de Baixo, resultando em "
           f"{q1['dist']['Alto']} Alto, {q1['dist']['Baixo']} Baixo e {q1['dist']['Moderado']} Moderado. As linhas novas seguem a "
           "lógica da tabela original (renda alta tende a risco menor; história ruim e renda baixa, a risco maior). "
           "No original, o exemplo E13 trazia “baixo” em minúscula; foi normalizado para “Baixo”.", "corpo"))
cab = ["Ex.", "Hist. Crédito", "Dívida", "Garantia", "Renda", "Tempo Emp.", "Faixa Etária", "Risco"]
linhas = [cab] + [[d["Exemplo"], d["Historia_Credito"], d["Divida"], d["Garantia"], d["Renda"], d["Tempo_Emprego"],
                   d["Faixa_Etaria"], d["Risco"]] for d in dados]
extra = [("BACKGROUND", (0, i), (-1, i), colors.HexColor("#fff6dc")) for i in range(15, 31)]
H.append(tabela(linhas, [1.1 * cm, 2.6 * cm, 1.7 * cm, 2.0 * cm, 2.8 * cm, 2.2 * cm, 2.3 * cm, 2.1 * cm],
                zebra=False, extra=extra))
H.append(P("Linhas em branco: base original (E1–E14, com os 2 atributos novos preenchidos). Linhas amarelas: exemplos novos (E15–E30). "
           "Tempo_Emprego e Faixa_Etaria foram gerados de modo pseudoaleatório (semente 11142), de propósito pouco informativos; "
           "entre várias sementes testadas, escolheu-se uma em que as três árvores resultam distintas, para que a comparação do item (iv) seja "
           "instrutiva. Os dados estão em <font name='DV-M'>dados/q1_base_ampliada.csv</font> e <font name='DV-M'>.arff</font> (Weka).", "leg"))

H.append(P("1.2 Fórmulas usadas (item ii)", "h2"))
H.append(tabela([
    ["Algoritmo", "Critério de escolha do atributo", "Tipo de divisão"],
    ["ID3", "Ganho de informação: Ganho(S,A) = E(S) − Σ (|Sv|/|S|)·E(Sv),  com E(S) = −Σ pᵢ·log₂ pᵢ", "multivalorada (um ramo por valor)"],
    ["C4.5", "Razão de ganho: RG(S,A) = Ganho(S,A) / InfoDiv(S,A),  InfoDiv = −Σ (|Sv|/|S|)·log₂(|Sv|/|S|). "
             "Heurística original: só concorrem atributos com ganho ≥ ganho médio.", "multivalorada"],
    ["CART", "Índice de Gini: Gini(S) = 1 − Σ pᵢ². Escolhe a partição binária que minimiza "
             "(|S₁|/|S|)·Gini(S₁) + (|S₂|/|S|)·Gini(S₂).", "binária (agrupa valores em dois subconjuntos)"],
], [2.0 * cm, 11 * cm, 4 * cm]))
H.append(Spacer(1, 5))


def entropia_dist(dist):
    n = sum(dist.values())
    return -sum(v / n * math.log2(v / n) for v in dist.values() if v)


raiz = q1["ID3"]["trace"][0]
H.append(P("Conta do nó raiz (ID3) — para conferir à mão", "h3"))
d0 = q1["dist"]
H.append(P(f"E(S) = −[10/30·log₂(10/30) + 11/30·log₂(11/30) + 9/30·log₂(9/30)] = <b>{f4(raiz['entropia'])}</b> bit. "
           "Para o atributo <b>Renda</b> (3 valores):", "corpo"))
part = A.particiona(dados, "Renda")
lin = [["Valor de Renda", "|Sv|", "Distribuição (Alto/Baixo/Moderado)", "E(Sv)", "|Sv|/30 · E(Sv)"]]
soma = 0
for v, sub in sorted(part.items()):
    c = A.contagem(sub)
    e = A.entropia(sub)
    soma += len(sub) / 30 * e
    lin.append([v, str(len(sub)), f"{c.get('Alto', 0)} / {c.get('Baixo', 0)} / {c.get('Moderado', 0)}", f4(e), f4(len(sub) / 30 * e)])
lin.append(["Σ", "30", "", "", f4(soma)])
H.append(tabela(lin, [3.6 * cm, 1.4 * cm, 6 * cm, 2.6 * cm, 3.4 * cm]))
H.append(P(f"Ganho(S, Renda) = {f4(raiz['entropia'])} − {f4(soma)} = <b>{f4(raiz['entropia'] - soma)}</b>. "
           "Repetindo para os 6 atributos obtém-se a tabela a seguir; Renda tem o maior ganho e vira a raiz.", "corpo"))

NOME = {"Historia_Credito": "Historia_Credito", "Divida": "Divida", "Garantia": "Garantia", "Renda": "Renda",
        "Tempo_Emprego": "Tempo_Emprego", "Faixa_Etaria": "Faixa_Etaria"}


def tabela_raiz(tr, comrazao):
    cab = ["Atributo", "Ganho", "InfoDiv", "Razão de ganho"] if comrazao else ["Atributo", "Ganho"]
    lin = [cab]
    for t in tr["tabela"]:
        l = [t["attr"], f4(t["ganho"])]
        if comrazao:
            l += [f4(t["split_info"]), f4(t["razao"])]
        lin.append(l)
    ext = [("BACKGROUND", (0, i + 1), (-1, i + 1), DEST) for i, t in enumerate(tr["tabela"]) if t["attr"] == tr["escolhido"]]
    return tabela(lin, [4.4 * cm, 2.6 * cm, 2.6 * cm, 3.2 * cm] if comrazao else [4.4 * cm, 2.6 * cm], extra=ext, zebra=False)


H.append(KeepTogether([P("<b>ID3 — raiz</b> (E(S) = " + f4(raiz["entropia"]) + ")", "corpo"), tabela_raiz(raiz, False)]))
H.append(Spacer(1, 6))

H.append(P("1.3 ID3 — passo a passo e árvore", "h2"))
lin = [["Nó (caminho)", "n / distribuição", "E(S)", "Ganho dos atributos candidatos", "Escolhido"]]
for t in q1["ID3"]["trace"]:
    g = "; ".join(f"{x['attr'].replace('_', ' ')[:11]} {f3(x['ganho'])}" for x in t["tabela"])
    d = t["dist"]
    lin.append([t["caminho"].replace("raiz > ", "").replace("raiz", "raiz"), f"{t['n']}: " + "/".join(f"{k[0]}{v}" for k, v in d.items()),
                f3(t["entropia"]), g, t["escolhido"]])
H.append(tabela(lin, [3.4 * cm, 2.4 * cm, 1.2 * cm, 8.0 * cm, 2.0 * cm], estilo="cel"))
H.append(P("Distribuição: A = Alto, B = Baixo, M = Moderado. Em cada nó o ganho é recalculado só com os exemplos que chegaram até ele "
           "e sem os atributos já usados no caminho.", "leg"))
H.append(img("resultados/q1_arvore_ID3.png", 15.5 * cm))
H.append(PageBreak())

H.append(P("1.4 C4.5 — passo a passo e árvore", "h2"))
r45 = q1["C4.5"]["trace"][0]
H.append(P("O C4.5 usa a razão de ganho, que penaliza atributos com muitos valores bem distribuídos (InfoDiv alto). "
           "Raiz: ganho médio dos atributos = " + f4(sum(t["ganho"] for t in r45["tabela"]) / len(r45["tabela"])) +
           "; concorrem os de ganho maior ou igual a esse valor, e vence a maior razão de ganho.", "corpo"))
H.append(tabela_raiz(r45, True))
H.append(Spacer(1, 6))
lin = [["Nó (caminho)", "n", "Regra de escolha", "Candidatos (ganho → razão)", "Escolhido"]]
for t in q1["C4.5"]["trace"][1:]:
    g = "; ".join(f"{x['attr'].replace('_', ' ')[:10]} {f3(x['ganho'])}→{f3(x['razao'])}" for x in t["tabela"])
    lin.append([t["caminho"].replace("raiz > ", ""), str(t["n"]), t["regra"].replace("Ganho >= média", "ganho ≥ média").replace("maior Razão de Ganho", "maior RG"),
                g, t["escolhido"]])
H.append(tabela(lin, [3.2 * cm, 0.8 * cm, 3.4 * cm, 7.6 * cm, 2.0 * cm]))
no4 = [t for t in zip(q1["ID3"]["trace"], q1["C4.5"]["trace"]) if t[0]["escolhido"] != t[1]["escolhido"]]
if no4:
    a, b = no4[0]
    ga = {x["attr"]: x for x in a["tabela"]}
    H.append(P(f"<b>Onde ID3 e C4.5 divergem.</b> No nó “{a['caminho'].replace('raiz > ', '')}” (n={a['n']}), "
               f"{a['escolhido']} e {b['escolhido']} têm o mesmo ganho ({f4(ga[a['escolhido']]['ganho'])} e {f4(ga[b['escolhido']]['ganho'])}); "
               f"o ID3 desempata pela ordem dos atributos e fica com {a['escolhido']}, enquanto o C4.5, pela razão de ganho "
               f"({f4(ga[a['escolhido']]['razao'])} contra {f4(ga[b['escolhido']]['razao'])}), prefere {b['escolhido']}, que tem menos valores e divide "
               "os exemplos de forma mais econômica. Essa é a única diferença estrutural entre as duas árvores.", "nota"))
H.append(img("resultados/q1_arvore_C45.png", 15.5 * cm))

H.append(P("1.5 CART — passo a passo e árvore", "h2"))
H.append(P("O CART só faz divisões binárias. Para um atributo com 3 valores há 3 partições possíveis (um valor contra os outros dois); "
           "para 2 valores, 1 partição. Raiz: Gini(S) = 1 − (10/30)² − (11/30)² − (9/30)² = <b>" + f4(q1["gini_raiz"]) + "</b>. "
           "As melhores partições candidatas em cada nó:", "corpo"))
lin = [["Nó", "n", "Gini(S)", "3 melhores partições (Gini ponderado)", "Escolhida"]]
for t in q1["CART"]["trace"]:
    ms = "; ".join(f"{m['attr'].replace('_', ' ')} {{{', '.join(m['esq'])}}} {f3(m['gini'])}" for m in t["melhores"][:3])
    e = t["escolhido"]
    lin.append([t["caminho"].replace("raiz > ", "").replace("raiz", "raiz"), str(t["n"]), f3(t["gini"]), ms,
                f"{e['attr']} {{{', '.join(e['esq'])}}}"])
H.append(tabela(lin, [2.8 * cm, 0.8 * cm, 1.3 * cm, 8.2 * cm, 3.9 * cm]))
H.append(Spacer(1, 6))
H.append(img("resultados/q1_arvore_CART.png", 15.5 * cm))
H.append(PageBreak())

H.append(P("1.6 Bases de conhecimento — regras SE…ENTÃO (item iii)", "h2"))
for nome in ("ID3", "C4.5", "CART"):
    rs = q1[nome]["regras"]
    lin = [["Regra", "SE (condições)", "ENTÃO", "Cobre"]]
    for i, r in enumerate(rs, 1):
        lin.append([f"R{i}", " E ".join(r["conds"]), f"Risco = {r['classe']}", str(r["n"])])
    H.append(KeepTogether([P(f"Base de regras — {nome} ({len(rs)} regras)", "h3"), tabela(lin, [1.0 * cm, 11.3 * cm, 3.2 * cm, 1.5 * cm])]))
    H.append(Spacer(1, 4))
H.append(P("As regras do CART foram simplificadas: condições repetidas sobre o mesmo atributo foram fundidas "
           "(ex.: Renda ∈ {0–15k, 15–35k} E Renda = 0–15k → Renda = 0–15k).", "leg"))

H.append(P("1.7 Comparação e escolha da base de conhecimento (item iv)", "h2"))
rows = [["Critério", "ID3", "C4.5", "CART"]]
for lab, k, fmt in [("Folhas / nº de regras", "n_regras", str), ("Profundidade da árvore", "profundidade", str),
                    ("Condições por regra (média)", "media_conds", lambda x: f"{x:.2f}".replace(".", ",")),
                    ("Regras que cobrem só 1 exemplo", "regras_cobertura1", str),
                    ("Acurácia no treino", "acc_treino", pct)]:
    rows.append([lab] + [fmt(q1[n][k]) for n in ("ID3", "C4.5", "CART")])
rows.append(["Acurácia leave-one-out (30 exemplos)"] + [f"{pct(q1[n]['loo']['acc'])} (erros: {', '.join(q1[n]['loo']['erros'])})" for n in ("ID3", "C4.5", "CART")])
H.append(tabela(rows, [5.6 * cm, 3.8 * cm, 3.8 * cm, 3.8 * cm]))
H.append(P("Leave-one-out: para cada exemplo, a árvore é reconstruída sem ele e testada nele; é a estimativa honesta de generalização com poucos dados.", "leg"))
H.append(P("<b>Escolha: base de regras do C4.5.</b> Justificativas:", "corpo"))
for t in [
    "<b>Parcimônia sem perda de acerto.</b> Tem 7 regras, a menor base junto com o CART, e só 1 regra apoiada em um único exemplo (ID3 e CART têm 2). "
    "Regras apoiadas em um só caso tendem a ser ruído memorizado.",
    "<b>Legibilidade para o analista de crédito.</b> A divisão multivalorada dá regras curtas (2,14 condições em média) que usam o vocabulário do domínio: "
    "“renda de 15 a 35k, adulto e garantia adequada → risco baixo”. As regras do CART exigem raciocínio por conjuntos (“∈ {Adulto, Maduro}”) e a árvore chega a 4 níveis.",
    "<b>Atributo mais sensato no nó pequeno.</b> Onde ID3 e C4.5 divergem, a razão de ganho escolheu Garantia (conceito direto de mitigação de risco) em vez de História de crédito.",
    "<b>Critério menos enviesado.</b> A razão de ganho corrige a preferência do ganho puro por atributos com muitos valores, relevante se a base real tiver mais atributos.",
]:
    H.append(P("• " + t, "corpo"))
H.append(P("<b>Ressalvas.</b> (a) O ID3 teve 1 erro a menos no leave-one-out (96,7% contra 93,3%), mas a diferença é de um único exemplo em 30 e não "
           "é estatisticamente significativa; a escolha se apoia em simplicidade e interpretabilidade, não nesse ponto. (b) As bases do ID3 e do C4.5 "
           "<b>não cobrem</b> a combinação Renda 15–35k com Faixa_Etaria = Maduro (não há exemplo assim); o CART cobre, porque agrupa valores. Em produção "
           "convém acrescentar uma regra de segurança (por ex. encaminhar a análise manual) ou coletar exemplos desse caso. (c) Com 30 exemplos fictícios, "
           "nada disso substitui validação com dados reais. A base escolhida está implementada como base de conhecimento do shell da questão 5 "
           "(<font name='DV-M'>risco_credito.json</font>) e reproduz o risco dos 30 exemplos nos testes.", "nota"))
H.append(PageBreak())

# ================================================================================ QUESTÃO 2
H.append(P("Questão 2 — ID3, C4.5 e CART com implementações de biblioteca", "h1"))
H.append(P("Usou-se o <b>scikit-learn 1.9</b> sobre a mesma base ampliada (atributos categóricos convertidos em variáveis 0/1, <i>one-hot</i>). "
           "Ponto importante: o scikit-learn implementa uma versão otimizada do <b>CART</b> (divisões binárias) e <b>não possui ID3 nem C4.5 puros</b> "
           "(sem divisão multivalorada e sem razão de ganho). O que a biblioteca permite é <font name='DV-M'>criterion='gini'</font> (CART) e "
           "<font name='DV-M'>criterion='entropy'</font> (árvore binária guiada por ganho de informação, a aproximação mais próxima de ID3/C4.5). "
           "Por isso, para ter ID3 e C4.5 fiéis, a questão 2 também usa as implementações próprias de <font name='DV-M'>arvores.py</font> "
           "(as mesmas da questão 1, escritas do zero), e o <font name='DV-M'>.arff</font> permite repetir C4.5 (J48) no Weka.", "corpo"))
lin = [["Modelo", "Folhas", "Profund.", "Acurácia treino", "Acurácia LOO"]]
for k, v in q2.items():
    lin.append([f"scikit-learn — {k}", str(v["folhas"]), str(v["profundidade"]), pct(v["acc_treino"]), pct(v["loo"])])
for n in ("ID3", "C4.5", "CART"):
    lin.append([f"própria — {n} (multivalorada)" if n != "CART" else "própria — CART (subconjuntos)", str(q1[n]["folhas"]),
                str(q1[n]["profundidade"]), pct(q1[n]["acc_treino"]), pct(q1[n]["loo"]["acc"])])
H.append(tabela(lin, [7.0 * cm, 2 * cm, 2 * cm, 3 * cm, 3 * cm]))
H.append(P("A diferença de LOO entre o CART do scikit-learn (86,7%) e o CART próprio (93,3%) vem da forma de dividir: com <i>one-hot</i>, o scikit-learn só "
           "testa “atributo = valor?”, enquanto o CART clássico agrupa valores em subconjuntos (ex.: {Boa, Desconhecida} contra {Ruim}), o que generaliza melhor "
           "aqui. Com 30 exemplos, 1 acerto a mais ou a menos é 3,3 pontos percentuais.", "corpo"))
H.append(img("resultados/q2_gini.png", 16 * cm))
H.append(P("Árvore CART (gini) do scikit-learn. Cada folha mostra n e a distribuição das classes.", "leg"))
H.append(P("Com <font name='DV-M'>criterion='entropy'</font> a árvore resultante é estruturalmente idêntica nesta base (mesmas 7 folhas); "
           "difere só na estimativa LOO (" + pct(q2['Ganho de informação (entropy)']['loo']) + "). Regras extraídas da árvore (“≠ v” significa “diferente de v”, "
           "consequência da codificação one-hot):", "corpo"))
lin = [["Regra", "SE", "ENTÃO", "Cobre"]]
for i, r in enumerate(q2["CART (gini)"]["regras"], 1):
    lin.append([f"R{i}", " E ".join(r["conds"]), f"Risco = {r['classe']}", str(r["n"])])
H.append(tabela(lin, [1.0 * cm, 12.0 * cm, 2.8 * cm, 1.2 * cm]))
H.append(P("As regras do ID3, C4.5 e CART próprios estão na seção 1.6. O processo de construção de cada árvore (nó a nó) está nas tabelas das seções 1.3–1.5, "
           "geradas pelo mesmo código.", "leg"))
H.append(PageBreak())

# ================================================================================ QUESTÃO 3
H.append(P("Questão 3 — Árvore de decisão no IBM HR Analytics Employee Attrition", "h1"))
H.append(P("<b>Base:</b> IBM HR Analytics Employee Attrition &amp; Performance (Kaggle), obtida de uma cópia pública do arquivo original, com "
           f"{q34['n']} funcionários e 35 colunas (sem valores ausentes). Variável-alvo: <b>Attrition</b> (Yes = funcionário saiu; classe positiva). "
           f"Balanço: {q34['balanco']['No']} No e {q34['balanco']['Yes']} Yes ({pct(q34['balanco']['Yes'] / q34['n'])} de saídas).", "corpo"))
H.append(P("<b>Preparação.</b> Removidas 4 colunas sem informação (EmployeeCount, Over18, StandardHours constantes; EmployeeNumber, identificador). "
           "Variáveis categóricas em one-hot. Divisão estratificada 70% treino ({} ex.) / 30% teste ({} ex.), semente 42. "
           "Os hiperparâmetros (critério, profundidade máx., folha mínima, pesos de classe) foram escolhidos por busca em grade com validação cruzada de 5 "
           "partições <b>apenas no treino</b>, otimizando F1; o teste só foi usado na avaliação final.".format(q34['treino'], q34['teste']), "corpo"))
bp = q3["melhores_parametros"]
H.append(P(f"<b>Modelo escolhido:</b> critério = {bp['criterion']}, max_depth = {bp['max_depth']}, min_samples_leaf = {bp['min_samples_leaf']}, "
           f"class_weight = {bp['class_weight']} ({q3['folhas']} folhas). F1 médio na validação cruzada do treino: {f3(q3['f1_cv_treino'])}.", "corpo"))
H.append(img("resultados/q3_arvore.png", 17 * cm))
H.append(P("Árvore aprendida no treino. Os números nas folhas são contagens reais (não ponderadas) de funcionários que ficam (No) e saem (Yes).", "leg"))
H.append(P("Regras extraídas da árvore", "h3"))
lin = [["Regra", "SE", "ENTÃO (decisão)", "Treino: n (Yes)"]]
for i, r in enumerate(q3["regras"], 1):
    conds = " E ".join(c.replace("OverTime ≠ No", "OverTime = Yes") for c in r["conds"])
    lin.append([f"R{i}", conds, "sai (Yes)" if r["classe"] == "Yes" else "fica (No)", f"{r['n']} ({r['yes']}, {pct(r['p_yes'])})"])
H.append(tabela(lin, [1.0 * cm, 10.2 * cm, 2.6 * cm, 3.2 * cm]))
H.append(P("Como o modelo usa class_weight='balanced', ele decide “sai” em folhas onde só uma minoria realmente sai (ex.: 247 funcionários com 19% de saídas): "
           "o peso maior da classe rara desloca o limiar para favorecer o recall. É uma escolha deliberada, não um erro.", "leg"))
H.append(P("Avaliação", "h3"))
t = q3["teste"]
m = t["matriz"]
H.append(tabela([
    ["Métrica (classe positiva = Yes)", "Teste (441 ex.)", "Treino", "CV 5-fold na base toda (média ± dp)"],
    ["Acurácia", pct(t["acuracia"]), pct(q3["treino_metricas"]["acuracia"]), f"{pct(q3['cv5_base_toda']['accuracy'][0])} ± {pct(q3['cv5_base_toda']['accuracy'][1])}"],
    ["Precision", f3(t["precision"]), f3(q3["treino_metricas"]["precision"]), f"{f3(q3['cv5_base_toda']['precision'][0])} ± {f3(q3['cv5_base_toda']['precision'][1])}"],
    ["Recall", f3(t["recall"]), f3(q3["treino_metricas"]["recall"]), f"{f3(q3['cv5_base_toda']['recall'][0])} ± {f3(q3['cv5_base_toda']['recall'][1])}"],
    ["F1-score", f3(t["f1"]), f3(q3["treino_metricas"]["f1"]), f"{f3(q3['cv5_base_toda']['f1'][0])} ± {f3(q3['cv5_base_toda']['f1'][1])}"],
], [5 * cm, 3.2 * cm, 3 * cm, 5.8 * cm]))
H.append(Spacer(1, 5))
H.append(tabela([["Matriz de confusão (teste)", "Previsto: fica (No)", "Previsto: sai (Yes)"],
                 ["Real: fica (No)", f"{m['tn']} (VN)", f"{m['fp']} (FP)"], ["Real: sai (Yes)", f"{m['fn']} (FN)", f"{m['tp']} (VP)"]],
                [5 * cm, 4.5 * cm, 4.5 * cm]))
H.append(P(f"<b>Leitura.</b> A árvore identifica {pct(t['recall'])} das saídas reais (recall), ao custo de muitos alarmes falsos: de cada 100 alertas de “vai sair”, cerca de "
           f"{round(100 * t['precision'])} acertam (precision). A acurácia de {pct(t['acuracia'])} está <b>abaixo</b> do baseline “ninguém sai” "
           f"({pct(q34['baseline_acuracia_sempre_No'])}) — esperado ao priorizar a detecção da classe rara; para RH, deixar de ver quem vai sair costuma custar mais que um alerta "
           "desnecessário, mas essa troca deve ser decidida com o negócio. Treino e teste são próximos, sinal de que a profundidade 3 não sobreajusta. "
           "Variáveis que mais pesam: " + ", ".join(f"{n.replace('=', ' = ')} ({pct(v)})" for n, v in q3["importancias"][:4]) +
           ". Esses atributos (pouca experiência total, horas extras, renda mensal baixa) são coerentes com o que se espera sobre rotatividade; "
           "a árvore indica associação, não causa.", "corpo"))
H.append(PageBreak())

# ================================================================================ QUESTÃO 4
H.append(P("Questão 4 — Regras geradas diretamente com PRISM", "h1"))
H.append(P("<b>Algoritmo.</b> O PRISM (Cendrowska, 1987) é um algoritmo de cobertura: para a classe-alvo, começa com uma regra vazia e acrescenta, a cada passo, a "
           "condição atributo = valor com maior precisão p/t (p = exemplos da classe cobertos; t = exemplos cobertos), desempatando por maior p, até a regra ficar "
           "100% precisa; remove os exemplos cobertos e repete até cobrir a classe. Foi <b>implementado do zero</b> (<font name='DV-M'>q3_q4_hr.py</font>). "
           "Como o PRISM trabalha com atributos categóricos, os numéricos com mais de 6 valores foram discretizados em 4 faixas por quantis, com cortes calculados só no treino.", "corpo"))
H.append(P("<b>Uso.</b> Regras aprendidas para a classe “Yes” (sai) no mesmo conjunto de treino da questão 3; na classificação aplica-se a primeira regra que dispara "
           "(ordenadas por precisão e cobertura) e, se nenhuma dispara, prediz “No”. Avaliado no mesmo conjunto de teste.", "corpo"))
lin = [["Variante", "Regras", "Cond./regra", "Teste: acur.", "Precision", "Recall", "F1", "Treino: F1"]]
for k, nome in [("padrao", "PRISM puro"), ("cobertura_min_5", "PRISM, só regras com ≥ 5 exemplos")]:
    v = q4[k]
    lin.append([nome, str(v["n_regras"]), f"{v['media_condicoes']:.1f}".replace(".", ","), pct(v["teste"]["acuracia"]), f3(v["teste"]["precision"]),
                f3(v["teste"]["recall"]), f3(v["teste"]["f1"]), f3(v["treino"]["f1"])])
lin.append(["Árvore (questão 3)", str(len(q3["regras"])), "3", pct(q3["teste"]["acuracia"]), f3(q3["teste"]["precision"]), f3(q3["teste"]["recall"]),
            f3(q3["teste"]["f1"]), f3(q3["treino_metricas"]["f1"])])
H.append(tabela(lin, [4.6 * cm, 1.3 * cm, 1.8 * cm, 2.1 * cm, 1.9 * cm, 1.7 * cm, 1.5 * cm, 2.1 * cm]))
H.append(Spacer(1, 4))
for k, lab in [("padrao", "PRISM puro"), ("cobertura_min_5", "PRISM ≥ 5")]:
    mm = q4[k]["teste"]["matriz"]
    H.append(P(f"Matriz de confusão no teste — {lab}: VN {mm['tn']}, FP {mm['fp']}, FN {mm['fn']}, VP {mm['tp']}.", "leg"))
H.append(P("<b>Leitura.</b> O PRISM puro acerta 100% do treino (F1 = 1,00) com " + str(q4["padrao"]["n_regras"]) + " regras de ~3,5 condições, cada uma cobrindo poucos "
           "funcionários — memorização típica de um algoritmo sem poda — e cai para F1 = " + f3(q4["padrao"]["teste"]["f1"]) + " no teste, abaixo da árvore (" + f3(q3["teste"]["f1"]) + "). "
           "Filtrando só as regras com pelo menos 5 exemplos de apoio, restam " + str(q4["cobertura_min_5"]["n_regras"]) + " regras muito precisas (precision " +
           f3(q4["cobertura_min_5"]["teste"]["precision"]) + ") que detectam só " + pct(q4["cobertura_min_5"]["teste"]["recall"]) + " das saídas: boas para alertas de alta confiança, "
           "insuficientes como detector geral. A árvore da questão 3 fica melhor em F1 e em recall; o PRISM filtrado, em precision. Regras como “JobRole = Sales Representative E "
           "WorkLifeBalance = 4” cobrem poucos casos e provavelmente refletem acaso da amostra, não padrão geral.", "corpo"))
H.append(P("Regras do PRISM com cobertura ≥ 5 (todas as regras da variante filtrada)", "h3"))
lin = [["#", "SE", "ENTÃO", "Treino: p/t"]]
for i, r in enumerate(q4["cobertura_min_5"]["regras"], 1):
    lin.append([str(i), " E ".join(r["conds"]), "Attrition = Yes", f"{r['p']}/{r['t']}"])
H.append(tabela(lin, [0.8 * cm, 12.3 * cm, 2.6 * cm, 1.3 * cm]))
H.append(P("As 10 regras de maior cobertura do PRISM puro (as " + str(q4["padrao"]["n_regras"]) + " regras completas estão em <font name='DV-M'>resultados/q4_regras_prism.csv</font>)", "h3"))
lin = [["#", "SE", "Treino: p/t"]]
for i, r in enumerate(q4["padrao"]["regras"][:10], 1):
    lin.append([str(i), " E ".join(r["conds"]), f"{r['p']}/{r['t']}"])
H.append(tabela(lin, [0.8 * cm, 14.2 * cm, 2.0 * cm]))
H.append(PageBreak())

# ================================================================================ QUESTÃO 5
H.append(P("Questão 5 — Shell genérico para sistemas baseados em conhecimento", "h1"))
H.append(P("O shell foi construído em Python/Flask como uma ferramenta <b>sem nenhum conhecimento de domínio</b>: todo o conhecimento está em arquivos JSON "
           "(<font name='DV-M'>shell_sbc/bases/</font>). A mesma ferramenta atende diagnóstico de equipamentos, classificação de animais e análise de risco de crédito, "
           "e uma aplicação nova surge apenas ao criar uma base no editor.", "corpo"))
H.append(img("resultados/q5_arquitetura.png", 13.5 * cm))
H.append(P("Arquitetura implementada, correspondente ao diagrama da lista.", "leg"))
H.append(P("5.1 Módulos", "h2"))
H.append(tabela([
    ["Módulo", "Arquivo", "Responsabilidade"],
    ["Base de conhecimento", "base_conhecimento.py", "Fatos, regras SE…ENTÃO (operadores = != < <= > >=), metadados dos atributos (rótulo, tipo, valores, pergunta), "
     "validação (id repetido, atributo inalcançável, ciclos, regras contraditórias), JSON."],
    ["Editor da base", "aba Editor + /api/bases", "Criar/editar/excluir regras (sintaxe textual com checagem), fatos e atributos; objetivos; nova base, importar e exportar JSON; painel de validação."],
    ["Engenho de inferência", "motor_inferencia.py", "Encadeamento para frente, para trás e misto; resolução de conflitos; refração; detecção de ciclos."],
    ["Explicação", "explicacao.py", "POR QUÊ? (cadeia de submetas), COMO? (árvore de derivação), POR QUE NÃO? e trilha cronológica."],
    ["Interface", "interface_nl.py, dialogo.py, app.py, static/", "Diálogo em português: perguntas geradas da base, respostas livres, fatos em frases, comandos; interface web."],
], [3.2 * cm, 3.6 * cm, 10.2 * cm]))
H.append(P("5.2 Representação e inferência", "h2"))
H.append(P("<b>Regra:</b> <font name='DV-M'>R3: SE tem_penas = sim E poe_ovos = sim ENTÃO classe = ave</font>. Um fato é um par atributo = valor; a memória de trabalho "
           "guarda, para cada fato, sua proveniência (usuário, base ou regra com as premissas usadas), que alimenta o COMO?.", "corpo"))
H.append(tabela([
    ["Estratégia", "Funcionamento"],
    ["Para frente", "Calcula a agenda de regras aplicáveis, escolhe uma (prioridade → especificidade → ordem), dispara, repete até saturar. Cada regra dispara no máximo uma vez (refração). "
                    "Conclusão conflitante com fato já estabelecido é registrada como conflito e não sobrescreve."],
    ["Para trás", "Meta = atributo-objetivo. Para cada regra candidata que conclui a meta (filtrando pelo valor desejado, não apenas pelo atributo), prova as condições recursivamente; "
                  "submeta sem regra e “perguntável” gera uma pergunta ao usuário. Regras com condição já sabidamente falsa são podadas antes de perguntar qualquer coisa; ciclos são detectados. "
                  "Implementado como gerador, o que permite o diálogo interativo."],
    ["Misto", "Satura para frente com os fatos iniciais; depois persegue o objetivo para trás e, após cada resposta do usuário, volta a saturar para frente. "
              "Aproveita tudo o que cada resposta permite deduzir."],
], [2.6 * cm, 14.4 * cm]))
H.append(P("5.3 Explicação", "h2"))
H.append(P("Transcrição real de uma consulta (base de diagnóstico, estratégia para trás, objetivo “ação recomendada”), incluindo POR QUÊ? no meio e COMO? no final:", "corpo"))
H.append(codigo("\n".join(q5["transcricao"]), 112))
H.append(P("POR QUE NÃO? — numa consulta que não conclui, o sistema lista cada regra candidata e a condição que falhou ou ficou desconhecida "
           "(trecho inicial):", "corpo"))
H.append(codigo("\n".join(q5["por_que_nao"]["texto"][:11]), 112))
H.append(PageBreak())
H.append(P("5.4 Interface com diálogo em linguagem natural", "h2"))
H.append(P("Nenhum termo de domínio está no código: as perguntas vêm do campo <i>pergunta</i> do atributo, e o vocabulário que o sistema reconhece vem dos rótulos e valores da base. "
           "O usuário pode responder “sim”, “não”, “não sei”, o número da opção ou o nome dela (“acima de 35k”), contar vários fatos numa frase (“o animal tem penas e não voa”, "
           "reconhecendo negação e “sem X”), e pedir “por quê?”, “como?”, “por que não …?”, “fatos”, “reiniciar” e “ajuda”. Se a resposta for ambígua, o sistema repete a pergunta com as opções. "
           "A interpretação é por regras e vocabulário (não usa modelo de linguagem), então frases muito livres podem não ser entendidas; nesse caso há botões de resposta.", "corpo"))
H.append(img("resultados/q5_tela_consulta_como.png", 15.5 * cm))
H.append(P("Consulta para trás: pergunta com botões, deduções exibidas e, à direita, a árvore do COMO? para o fato concluído.", "leg"))
H.append(img("resultados/q5_tela_frente.png", 15.5 * cm))
H.append(P("Encadeamento para frente: fatos informados em frase livre (e formulário de entradas ao lado); o sistema deduz classe e animal.", "leg"))
H.append(PageBreak())
H.append(P("5.5 Bases de exemplo, testes e experimentos", "h2"))
H.append(tabela([
    ["Base", "Domínio", "Regras", "Observação"],
    ["animais", "classificação de animais", "16", "2 níveis de encadeamento (características → classe → espécie)"],
    ["diagnostico_computador", "diagnóstico de equipamento", "24", "3–4 níveis (sintomas → alimentação → problema → ação)"],
    ["risco_credito", "análise de risco de crédito", "7", "regras do C4.5 da questão 1; reproduzem o risco dos 30 exemplos"],
], [3.8 * cm, 4.2 * cm, 1.5 * cm, 7.5 * cm]))
H.append(Spacer(1, 5))
H.append(P("<b>Testes automatizados: 56</b> (<font name='DV-M'>python3 -m unittest discover -s testes</font>), cobrindo sintaxe e editor, os três encadeamentos, "
           "prioridade/especificidade/refração, ciclos, POR QUÊ?/COMO?/POR QUE NÃO?, interpretação de linguagem natural, o diálogo completo e a API web. "
           "Um teste confere que, para os 30 exemplos da questão 1, as três estratégias chegam ao risco registrado na base. A interface também foi percorrida "
           "em navegador (consulta, explicação, editor).", "corpo"))
H.append(P("Perguntas feitas por estratégia (cenários de diagnóstico e animais; respostas completas e consistentes):", "h3"))
lin = [["Base", "Cenário", "Entradas possíveis", "Para trás", "Misto", "Para frente (precisa de todas)", "Conclusão"]]
for r in q5["comparacao"]:
    lin.append([r["base"].replace("diagnostico_computador", "diagnóstico"), r["cenario"], str(r["total_atributos_entrada"]), str(r["tras"]["perguntas"]),
                str(r["misto"]["perguntas"]), str(r["total_atributos_entrada"]), "correta" if r["tras"]["valor"] == r["misto"]["valor"] == r["frente"]["valor"] else "difere"])
H.append(tabela(lin, [2.3 * cm, 3.2 * cm, 2.0 * cm, 1.7 * cm, 1.4 * cm, 3.5 * cm, 2.9 * cm]))
H.append(Spacer(1, 4))
mm = mc
H.append(P("O encadeamento para trás pergunta só o necessário (2 a 7 de 10–12 entradas), enquanto o para frente exige que o usuário já tenha todos os dados. "
           "Em 1000 cenários aleatórios por base, o número médio de perguntas foi: diagnóstico " + f"{mm['diagnostico_computador']['media_tras']:.2f}".replace(".", ",") +
           ", animais " + f"{mm['animais']['media_tras']:.2f}".replace(".", ",") + ", crédito " + f"{mm['risco_credito']['media_tras']:.2f}".replace(".", ",") +
           " — <b>idêntico</b> entre trás e misto, com as mesmas conclusões. Ou seja, nessas bases de cadeias lineares o misto não poupa perguntas; ele poupa quando há fatos "
           "iniciais que já permitem deduzir o objetivo (teste automatizado: com x = 1 dado, o misto responde sem perguntar nada e o só-trás ainda faz 1 pergunta), e deduz "
           "conclusões intermediárias fora do caminho do objetivo.", "corpo"))
H.append(P("5.6 Limitações conhecidas", "h2"))
for t in ["Atributos têm um único valor por vez e a lógica é booleana (sem fatores de certeza). Se duas regras aplicáveis concluem valores diferentes para o mesmo atributo, "
          "o resultado pode depender da estratégia (no para frente o conflito é registrado e exibido; no para trás vale a primeira regra provada). Cabe à base manter regras mutuamente exclusivas.",
          "Sem manutenção de verdade: um fato já usado em deduções não pode ser alterado na mesma consulta (é preciso reiniciar).",
          "A linguagem natural é limitada ao vocabulário da base; não há geração de texto livre.",
          "As sessões ficam em memória do servidor (servidor de desenvolvimento do Flask, uso local)."]:
    H.append(P("• " + t, "corpo"))
H.append(P("Como executar", "h3"))
H.append(codigo("cd shell_sbc\npip install flask\npython3 app.py            # abre em http://127.0.0.1:5000\npython3 -m unittest discover -s testes -v"))

doc = SimpleDocTemplate("relatorio_lista1_IA.pdf", pagesize=A4, leftMargin=2 * cm, rightMargin=2 * cm, topMargin=1.8 * cm,
                        bottomMargin=1.8 * cm, title="Lista 1 de IA — 2026.2", author="")
doc.build(H, onFirstPage=pagina, onLaterPages=pagina)
print("ok")
