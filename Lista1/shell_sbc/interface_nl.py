"""Módulo de INTERFACE: diálogo em linguagem natural (pt-BR), independente de domínio.

Toda a "língua" vem da própria base de conhecimento (rótulos, perguntas e valores dos
atributos); este módulo só sabe interpretar respostas e frases soltas usando esses
vocabulários. Não há nenhum termo de domínio fixo no código.

Capacidades
-----------
* formular perguntas a partir dos metadados do atributo;
* interpretar respostas: sim/não/não sei, opção por número ou por nome, números;
* extrair fatos de frases livres ("o animal tem penas e não voa");
* reconhecer pedidos de explicação: "por quê?", "como?", "por que não ...?";
* comandos: reiniciar, fatos, ajuda.
"""
from __future__ import annotations

import re

from base_conhecimento import BaseConhecimento, norm

SIM = r"(sim|s|yes|y|claro|com certeza|isso|exato|exatamente|correto|certo|verdade|afirmativo|positivo|tem|possui|ok)"
NAO = r"(nao|n|no|nunca|negativo|jamais|nenhum|nenhuma|falso|errado)"
NAO_SEI = r"(nao sei|n sei|ns|nao tenho certeza|desconheco|sei la|nao faco ideia|nao lembro)"
NEG_NA_FRASE = r"\b(nao|sem|nunca|nenhum|nenhuma|jamais)\b"


def chave(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", norm(s))


def exibir_valor(bc: BaseConhecimento, attr: str, valor) -> str:
    if valor is None:
        return "não sei"
    if bc.atributos.get(attr, {}).get("tipo") == "booleano":
        return "sim" if norm(valor) == "sim" else "não" if norm(valor) == "nao" else str(valor)
    return str(valor)


# ---------------------------------------------------------------------------
# Perguntas
# ---------------------------------------------------------------------------
def pergunta_para(bc: BaseConhecimento, attr: str) -> dict:
    meta = bc.atributos.get(attr, {})
    tipo = meta.get("tipo", "enum")
    vals = bc.valores_possiveis(attr)
    texto = meta.get("pergunta")
    if not texto:
        if tipo == "booleano":
            texto = f"{bc.rotulo(attr).capitalize()}?"
        elif tipo == "numero":
            texto = f"Qual é o valor de {bc.rotulo(attr)}?"
        else:
            texto = f"Qual é {bc.rotulo(attr)}?"
    if tipo == "booleano":
        opcoes = [{"valor": "sim", "rotulo": "sim"}, {"valor": "nao", "rotulo": "não"}]
    elif tipo == "numero" or not vals:
        opcoes = []
    else:
        opcoes = [{"valor": v, "rotulo": v} for v in vals]
    opcoes_nao_sei = {"valor": None, "rotulo": "não sei"}
    return {"texto": texto, "opcoes": opcoes + [opcoes_nao_sei], "tipo_attr": tipo}


# ---------------------------------------------------------------------------
# Intenções de alto nível
# ---------------------------------------------------------------------------
def achar_atributo(bc: BaseConhecimento, texto: str, so_derivaveis=False):
    """Atributo cujo nome ou rótulo aparece no texto (o mais longo vence)."""
    t = norm(texto)
    melhor, tam = None, 0
    for a in set(bc.atributos) | bc.derivaveis() | bc.usados_em_condicoes():
        if so_derivaveis and a not in bc.derivaveis():
            continue
        for nome in {norm(a.replace("_", " ")), norm(bc.rotulo(a))}:
            if len(nome) > tam and re.search(rf"(?<!\w){re.escape(nome)}(?!\w)", t):
                melhor, tam = a, len(nome)
    return melhor


def classificar(bc: BaseConhecimento, texto: str) -> dict:
    t = norm(texto).strip(" ?!.")
    if re.match(r"^(reiniciar|recomecar|comecar de novo|nova consulta|limpar)\b", t):
        return {"intencao": "reiniciar"}
    if re.match(r"^(ajuda|help|comandos|o que posso (dizer|fazer))\b", t):
        return {"intencao": "ajuda"}
    if re.match(r"^(fatos|memoria|o que voce sabe|o que sabe|o que ja sabe|estado)\b", t):
        return {"intencao": "fatos"}
    m = re.match(r"^por ?que nao\b(.*)$", t)
    if m:
        return {"intencao": "por_que_nao", "attr": achar_atributo(bc, m.group(1))}
    if re.match(r"^(por ?que|porque|pq|por qual motivo|pra que|para que)\b", t):
        return {"intencao": "por_que"}
    m = re.match(r"^como\b(.*)$", t)
    if m:
        resto = m.group(1)
        return {"intencao": "como", "attr": achar_atributo(bc, resto)}
    return {"intencao": "dado"}


# ---------------------------------------------------------------------------
# Respostas a uma pergunta
# ---------------------------------------------------------------------------
def _negado(t: str) -> bool:
    return bool(re.search(NEG_NA_FRASE, t))


def interpretar_resposta(bc: BaseConhecimento, attr: str, texto: str) -> dict:
    """Devolve {"estado": "valor"|"nao_sei"|"ambiguo", "valor":..., "msg":...}."""
    t = norm(texto).strip(" ?!.,;")
    if not t:
        return {"estado": "ambiguo", "msg": "Não recebi nenhuma resposta."}
    if re.match(rf"^{NAO_SEI}\b", t) or t in ("talvez", "?"):
        return {"estado": "nao_sei", "valor": None}
    meta = bc.atributos.get(attr, {})
    tipo = meta.get("tipo", "enum")

    if tipo == "booleano":
        if re.match(rf"^{NAO}\b", t) or re.search(r"\bnao\b", t):
            return {"estado": "valor", "valor": "nao"}
        if re.match(rf"^{SIM}\b", t):
            return {"estado": "valor", "valor": "sim"}
        # cita o próprio rótulo sem negação -> sim
        if achar_atributo(bc, t) == attr:
            return {"estado": "valor", "valor": "sim"}
        return {"estado": "ambiguo", "msg": "Responda com sim, não ou não sei."}

    if tipo == "numero":
        m = re.search(r"-?\d+(?:[.,]\d+)?", t.replace(" ", "") if re.search(r"\d\s\d{3}\b", t) else t)
        if m:
            return {"estado": "valor", "valor": m.group(0).replace(",", ".")}
        return {"estado": "ambiguo", "msg": "Preciso de um número."}

    vals = bc.valores_possiveis(attr)
    if tipo == "texto" and not vals:
        return {"estado": "valor", "valor": texto.strip()}
    # número = índice da opção
    if re.fullmatch(r"\d{1,2}", t) and vals and 1 <= int(t) <= len(vals):
        return {"estado": "valor", "valor": vals[int(t) - 1]}
    achados = []
    for v in vals:
        nv = norm(v)
        if re.search(rf"(?<!\w){re.escape(nv)}(?!\w)", t) or (len(chave(t)) >= 3 and (chave(v) in chave(t) or chave(t) == chave(v))):
            achados.append(v)
    # se um valor contém o outro (ex.: "alto"/"muito alto"), fica o mais longo
    achados = [v for v in achados if not any(v != w and norm(v) in norm(w) for w in achados)]
    if len(achados) == 1:
        v = achados[0]
        # "não tem garantia nenhuma": o próprio valor ("Nenhuma") é palavra de negação,
        # então a frase afirma o valor em vez de negá-lo.
        valor_e_negacao = bool(re.fullmatch(NEG_NA_FRASE.replace(r"\b", ""), norm(v)))
        if _negado(t) and not valor_e_negacao:
            resto = [x for x in vals if x != v]
            if len(resto) == 1:
                return {"estado": "valor", "valor": resto[0]}
            return {"estado": "ambiguo", "msg": f"Entendi que NÃO é «{v}». Qual das opções é então? ({', '.join(resto)})"}
        return {"estado": "valor", "valor": v}
    if len(achados) > 1:
        return {"estado": "ambiguo", "msg": f"Encontrei mais de uma opção ({', '.join(achados)}). Qual delas?"}
    if vals:
        return {"estado": "ambiguo", "msg": "Não reconheci a opção. Escolha uma: " + ", ".join(vals) + "."}
    return {"estado": "valor", "valor": texto.strip()}


# ---------------------------------------------------------------------------
# Fatos em frase livre
# ---------------------------------------------------------------------------
def _aliases(bc, attr):
    nomes = {norm(attr.replace("_", " ")), norm(bc.rotulo(attr))}
    for n in list(nomes):
        m = re.match(r"^(tem|possui|e|eh|esta|fica) (.+)$", n)
        if m:
            nomes.add(m.group(2))
    return sorted((n for n in nomes if n), key=len, reverse=True)


def extrair_fatos(bc: BaseConhecimento, texto: str):
    """Extrai (atributo, valor) de uma frase livre. Devolve (fatos, avisos)."""
    fatos, avisos = {}, []
    t = norm(texto)
    # 1) forma explícita: atributo = valor
    for m in re.finditer(r"([a-z0-9_]+)\s*=\s*([^;,]+)", t):
        a = next((x for x in bc.atributos if norm(x) == m.group(1)), None)
        if a:
            r = interpretar_resposta(bc, a, m.group(2))
            if r["estado"] == "valor":
                fatos[a] = r["valor"]
    clausulas = [c for c in re.split(r"[.;,\n]|\s+e\s+|\s+mas\s+", t) if c.strip()]
    entradas = [a for a in set(bc.atributos) | bc.usados_em_condicoes() if bc.perguntavel(a)]
    # valores que só existem em um atributo (permite dizer só "grande")
    donos = {}
    for a in entradas:
        for v in bc.valores_possiveis(a):
            donos.setdefault(norm(v), set()).add(a)
    for cl in clausulas:
        neg = _negado(cl)
        for a in entradas:
            if a in fatos:
                continue
            tipo = bc.atributos.get(a, {}).get("tipo", "enum")
            achou_rot = next((al for al in _aliases(bc, a)
                              if re.search(rf"(?<!\w){re.escape(al)}(?!\w)", cl)), None)
            if tipo == "booleano":
                if achou_rot:
                    fatos[a] = "nao" if neg else "sim"
            elif tipo == "numero":
                if achou_rot:
                    m = re.search(r"-?\d+(?:[.,]\d+)?", cl)
                    if m:
                        fatos[a] = m.group(0).replace(",", ".")
            else:
                vals = bc.valores_possiveis(a)
                hits = [v for v in vals if re.search(rf"(?<!\w){re.escape(norm(v))}(?!\w)", cl)
                        and (achou_rot or donos.get(norm(v)) == {a})]
                if len(hits) == 1:
                    if neg:
                        resto = [x for x in vals if x != hits[0]]
                        if len(resto) == 1:
                            fatos[a] = resto[0]
                        else:
                            avisos.append(f"Entendi que {bc.rotulo(a)} NÃO é «{hits[0]}», mas não sei qual é.")
                    else:
                        fatos[a] = hits[0]
    return fatos, avisos


# ---------------------------------------------------------------------------
# Textos
# ---------------------------------------------------------------------------
AJUDA = (
    "Você pode:\n"
    "• responder às perguntas (sim, não, não sei, o número da opção ou o nome dela);\n"
    "• informar fatos em frases livres, ex.: «o animal tem penas e não voa»;\n"
    "• digitar «por quê?» quando eu perguntar algo, para saber a razão da pergunta;\n"
    "• digitar «como?» (ou «como <atributo>?») para ver como cheguei a uma conclusão;\n"
    "• digitar «por que não <atributo>?» para saber o que impediu uma conclusão;\n"
    "• «fatos» mostra o que sei agora; «reiniciar» começa outra consulta."
)


def frase_conclusao(bc: BaseConhecimento, attr: str, valor) -> str:
    if valor is None:
        return f"Não consegui concluir «{bc.rotulo(attr)}» com as informações disponíveis."
    return f"Conclusão: {bc.rotulo(attr)} = {exibir_valor(bc, attr, valor)}."
