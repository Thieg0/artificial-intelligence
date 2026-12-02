"""Módulo de EXPLICAÇÃO: POR QUÊ?, COMO?, trilha de inferência e POR QUE NÃO?

* POR QUÊ?   — durante uma pergunta: por que o sistema está perguntando isso
               (cadeia de submetas/regras até o objetivo da consulta).
* COMO?      — para um fato já conhecido: de onde veio (usuário, base ou regra e,
               recursivamente, de que premissas a regra se valeu).
* TRILHA     — sequência cronológica de tudo o que aconteceu na consulta.
* POR QUE NÃO? — para um atributo sem valor: o que impediu cada regra candidata.
"""
from __future__ import annotations

from base_conhecimento import comparar
from motor_inferencia import Consulta


def _fmt(bc, attr, valor):
    return f"{bc.rotulo(attr)} = {valor}"


def por_que(c: Consulta) -> str:
    p = c.pergunta
    if not p:
        return "Não há pergunta em andamento."
    bc = c.bc
    attr = p["attr"]
    quadros = p["porque"]
    if not quadros:
        return (f"Estou perguntando '{bc.rotulo(attr)}' porque esse é o próprio objetivo da consulta "
                f"e nenhuma regra da base permite concluí-lo.")
    linhas = []
    q = quadros[-1]
    r = bc.regra(q["regra"])
    linhas.append(
        f"Estou perguntando '{bc.rotulo(attr)}' porque preciso verificar a condição «{q['condicao']}» "
        f"(condição {q['k'] + 1} de {len(r.se)}) da regra {r.id}.")
    linhas.append(f"  {r.texto()}")
    concl = ", ".join(x.texto() for x in r.entao)
    linhas.append(f"Se {r.id} for satisfeita, poderei concluir: {concl}.")
    for q in reversed(quadros[:-1]):
        r = bc.regra(q["regra"])
        linhas.append(f"Isso é necessário para a condição «{q['condicao']}» da regra {r.id}, "
                      f"que levaria a: {', '.join(x.texto() for x in r.entao)}.")
    linhas.append(f"No fim das contas, estou tentando determinar o objetivo '{bc.rotulo(quadros[0]['objetivo'])}'.")
    return "\n".join(linhas)


def como(c: Consulta, attr: str, _vistos=None) -> dict | None:
    """Árvore de derivação de um fato; None se o fato não é conhecido."""
    if attr not in c.mt:
        return None
    _vistos = _vistos or set()
    pv = c.prov[attr]
    no = {"attr": attr, "valor": c.mt[attr], "origem": pv["origem"], "regra": None,
          "regra_texto": None, "filhos": []}
    if pv["origem"] == "regra":
        r = c.bc.regra(pv["regra"])
        no["regra"] = r.id
        no["regra_texto"] = r.texto()
        if attr in _vistos:
            return no
        for a, _ in pv["premissas"]:
            filho = como(c, a, _vistos | {attr})
            if filho:
                no["filhos"].append(filho)
    return no


def como_texto(c: Consulta, attr: str) -> str:
    arv = como(c, attr)
    if arv is None:
        return f"Ainda não sei o valor de '{c.bc.rotulo(attr)}'. Posso explicar por que não, se quiser."
    linhas = []

    def rec(no, nivel):
        pad = "  " * nivel
        base = _fmt(c.bc, no["attr"], no["valor"])
        if no["origem"] == "usuario":
            linhas.append(f"{pad}• {base} — informado por você.")
        elif no["origem"] == "base":
            linhas.append(f"{pad}• {base} — fato registrado na base de conhecimento.")
        else:
            linhas.append(f"{pad}• {base} — concluído pela regra {no['regra']}:")
            linhas.append(f"{pad}    {no['regra_texto']}")
            if no["filhos"]:
                linhas.append(f"{pad}    porque:")
            for f in no["filhos"]:
                rec(f, nivel + 2)

    rec(arv, 0)
    return "\n".join(linhas)


def por_que_nao(c: Consulta, attr: str) -> str:
    bc = c.bc
    if attr in c.mt:
        return (f"Na verdade eu sei: {_fmt(bc, attr, c.mt[attr])}.\n" + como_texto(c, attr))
    regras = bc.regras_que_concluem(attr)
    if not regras:
        if attr in c.desconhecidos:
            return f"Você respondeu que não sabe '{bc.rotulo(attr)}', e nenhuma regra o conclui."
        if bc.perguntavel(attr):
            return f"'{bc.rotulo(attr)}' é um dado de entrada: ninguém o informou ainda."
        return f"Nenhuma regra da base conclui '{bc.rotulo(attr)}'."
    linhas = [f"Não consegui concluir '{bc.rotulo(attr)}'. Regras candidatas:"]
    for r in regras:
        linhas.append(f"  {r.texto()}")
        for cnd in r.se:
            av = cnd.avaliar(c.mt)
            if av is True:
                st = f"ok ({cnd.attr} = {c.mt[cnd.attr]})"
            elif av is False:
                st = f"FALHOU ({cnd.attr} = {c.mt[cnd.attr]})"
            elif cnd.attr in c.desconhecidos:
                st = "FALHOU (você disse que não sabe)"
            else:
                st = "desconhecido"
            linhas.append(f"      - {cnd.texto()}: {st}")
    return "\n".join(linhas)


def trilha(c: Consulta) -> list:
    """Trilha cronológica legível."""
    out = []
    for e in c.log:
        t = e["tipo"]
        if t == "fato":
            ori = {"usuario": "informado pelo usuário", "base": "fato da base",
                   "regra": f"deduzido por {e.get('regra')}"}.get(e["origem"], e["origem"])
            out.append({"tipo": "fato", "texto": f"fato: {_fmt(c.bc, e['attr'], e['valor'])} ({ori})", "attr": e["attr"]})
        elif t == "disparo":
            prem = "; ".join(f"{a}={v}" for a, v in e["premissas"])
            concl = "; ".join(f"{a}={v}" for a, v in e["conclusoes"]) or "(nada novo)"
            extra = f"  [concorrentes na agenda: {', '.join(e['concorrentes'])}]" if e["concorrentes"] else ""
            out.append({"tipo": "disparo", "texto": f"{e['regra']} disparou ({e['modo']}) — premissas: {prem} ⇒ {concl}{extra}", "regra": e["regra"]})
        elif t == "pergunta":
            out.append({"tipo": "pergunta", "texto": f"pergunta: {c.bc.rotulo(e['attr'])}?"})
        elif t == "resposta":
            out.append({"tipo": "resposta", "texto": f"resposta: {c.bc.rotulo(e['attr'])} = não sei"})
        elif t == "falha":
            out.append({"tipo": "falha", "texto": f"{e['regra']} descartada: «{e['condicao']}» não satisfeita ({e['motivo']})"})
        elif t == "conflito":
            out.append({"tipo": "conflito", "texto": f"conflito: {e['regra']} propôs {e['attr']}={e['proposto']}, mas já vale {e['mantido']} (mantido)"})
        elif t == "revisao":
            out.append({"tipo": "revisao", "texto": f"usuário revisou {e['attr']}: {e['antigo']} → {e['novo']}"})
    return out
