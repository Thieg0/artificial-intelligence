"""Módulo ENGENHO DE INFERÊNCIA: encadeamento para frente, para trás e misto.

O engenho é independente de domínio: só conhece a estrutura de uma BaseConhecimento.

Estado de uma consulta
----------------------
mt          memória de trabalho (atributo -> valor), os fatos conhecidos
prov        proveniência de cada fato (usuário, base, ou regra + premissas) -> COMO?
pilha       cadeia de submetas em andamento -> POR QUÊ?
log         trilha cronológica (perguntas, respostas, disparos, conflitos)

Estratégias
-----------
frente  data-driven: dispara regras aplicáveis até saturar a memória de trabalho.
tras    goal-driven: prova o objetivo; submetas sem regra são PERGUNTADAS ao usuário.
misto   começa saturando para frente com o que já se sabe; depois persegue o objetivo
        para trás e, a cada resposta do usuário, volta a saturar para frente
        (cada resposta aproveita tudo o que ela permite deduzir, evitando perguntas).

Resolução de conflitos (várias regras aplicáveis): maior prioridade, depois maior
especificidade (mais condições), depois ordem na base.
Refração: cada regra dispara no máximo uma vez por consulta.

Backward interativo: `consultar()` é um GERADOR. Ele emite eventos
{"tipo": "pergunta", ...} e o chamador devolve a resposta com `send(...)`:
um texto (valor), None (não sei) ou JA_RESPONDIDA (o fato foi informado antes).
"""
from __future__ import annotations

from base_conhecimento import BaseConhecimento, Condicao, Regra, comparar, norm

JA_RESPONDIDA = object()
MODOS = ("frente", "tras", "misto")


class ErroConsulta(RuntimeError):
    pass


class Consulta:
    def __init__(self, bc: BaseConhecimento, modo: str = "tras", objetivos=None):
        if modo not in MODOS:
            raise ErroConsulta(f"Modo inválido: {modo}. Use {MODOS}")
        self.bc = bc
        self.modo = modo
        self.objetivos = list(objetivos) if objetivos else list(bc.objetivos)
        if modo in ("tras", "misto") and not self.objetivos:
            raise ErroConsulta("Informe ao menos um objetivo para encadeamento para trás/misto")
        self.mt: dict = {}
        self.prov: dict = {}
        self.desconhecidos: set = set()
        self.disparadas: set = set()
        self.conflitos: list = []
        self.log: list = []
        self.pilha: list = []
        self.pergunta: dict | None = None
        self.finalizada = False
        self._ordem = 0
        self._premissas_usadas: set = set()
        for a, v in bc.fatos.items():
            self._afirmar(a, v, {"origem": "base"})

    # ------------------------------------------------------------------ fatos
    def _afirmar(self, attr, valor, origem: dict):
        self._ordem += 1
        self.mt[attr] = str(valor)
        self.desconhecidos.discard(attr)
        self.prov[attr] = {"valor": str(valor), "ordem": self._ordem, **origem}
        self.log.append({"tipo": "fato", "attr": attr, "valor": str(valor), "ordem": self._ordem,
                         "origem": origem.get("origem"), "regra": origem.get("regra")})

    def informar(self, attr: str, valor: str):
        """Fato fornecido espontaneamente pelo usuário (ex.: modo para frente)."""
        if attr in self.mt and comparar(self.mt[attr], "=", valor):
            return
        if attr in self._premissas_usadas:
            raise ErroConsulta(
                f"'{attr}' já foi usado em deduções desta consulta; reinicie para alterá-lo.")
        if attr in self.mt:
            self.log.append({"tipo": "revisao", "attr": attr, "antigo": self.mt[attr], "novo": str(valor)})
        self._afirmar(attr, valor, {"origem": "usuario"})

    # ---------------------------------------------------------------- frente
    def _aplicavel(self, r: Regra) -> bool:
        return all(c.avaliar(self.mt) is True for c in r.se)

    def _disparar(self, r: Regra, modo: str, conjunto: list | None = None) -> dict:
        premissas = [(c.attr, self.mt[c.attr]) for c in r.se]
        self._premissas_usadas.update(a for a, _ in premissas)
        concl = []
        for c in r.entao:
            if c.attr in self.mt:
                if comparar(self.mt[c.attr], "=", c.valor):
                    continue
                self.conflitos.append({"regra": r.id, "attr": c.attr, "proposto": c.valor,
                                       "mantido": self.mt[c.attr]})
                self.log.append({"tipo": "conflito", "regra": r.id, "attr": c.attr,
                                 "proposto": c.valor, "mantido": self.mt[c.attr]})
                continue
            self._afirmar(c.attr, c.valor, {"origem": "regra", "regra": r.id,
                                            "premissas": premissas, "modo": modo})
            concl.append((c.attr, c.valor))
        self.disparadas.add(r.id)
        rec = {"tipo": "disparo", "regra": r.id, "texto": r.texto(), "premissas": premissas,
               "conclusoes": concl, "modo": modo,
               "concorrentes": [x for x in (conjunto or []) if x != r.id]}
        self.log.append(rec)
        return rec

    def encadear_frente(self, modo: str = "frente") -> list:
        """Satura a memória de trabalho. Devolve os disparos feitos."""
        feitos = []
        while True:
            agenda = [(i, r) for i, r in enumerate(self.bc.regras)
                      if r.id not in self.disparadas and self._aplicavel(r)]
            if not agenda:
                return feitos
            agenda.sort(key=lambda t: (-t[1].prioridade, -len(t[1].se), t[0]))
            feitos.append(self._disparar(agenda[0][1], modo, [r.id for _, r in agenda]))

    # ------------------------------------------------------------------ trás
    def _candidatas(self, attr: str, cond: Condicao | None) -> list:
        """Regras que podem estabelecer a condição `cond` (ou o atributo, se cond=None)."""
        out = []
        for i, r in enumerate(self.bc.regras):
            for c in r.entao:
                if c.attr != attr:
                    continue
                if cond is None or comparar(c.valor, cond.op, cond.valor):
                    out.append((i, r))
                    break
        out.sort(key=lambda t: (-t[1].prioridade, -len(t[1].se), t[0]))
        return [r for _, r in out]

    def _provar(self, attr: str, cond: Condicao | None, em_curso: frozenset):
        """Gerador de submetas. Ao terminar, `attr` está em mt (ou não foi possível saber)."""
        if attr in self.mt or attr in em_curso:
            return
        em_curso = em_curso | {attr}
        tentadas: set = set()
        while attr not in self.mt:
            cands = [r for r in self._candidatas(attr, cond)
                     if r.id not in self.disparadas and r.id not in tentadas]
            if not cands:
                break
            # ordem de tentativa: prioridade, depois especificidade, depois ordem na base
            # (o autor da base controla a estratégia de perguntas via prioridade)
            cands.sort(key=lambda r: (-r.prioridade, -len(r.se), self.bc.regras.index(r)))
            r = cands[0]
            tentadas.add(r.id)
            # poda: se alguma condição já é sabidamente falsa, nem vale perguntar o resto
            falsa = next((c for c in r.se if c.avaliar(self.mt) is False), None)
            if falsa is not None:
                self.log.append({"tipo": "falha", "regra": r.id, "condicao": falsa.texto(),
                                 "motivo": f"{falsa.attr} = {self.mt[falsa.attr]}"})
                continue
            quadro = {"attr": attr, "regra": r, "cond": 0}
            self.pilha.append(quadro)
            ok = True
            for k, c in enumerate(r.se):
                quadro["cond"] = k
                if c.attr not in self.mt:
                    yield from self._provar(c.attr, c, em_curso)
                if c.avaliar(self.mt) is not True:
                    ok = False
                    self.log.append({"tipo": "falha", "regra": r.id, "condicao": c.texto(),
                                     "motivo": "desconhecido" if c.attr not in self.mt
                                     else f"{c.attr} = {self.mt[c.attr]}"})
                    break
            self.pilha.pop()
            if ok and r.id not in self.disparadas:
                self._disparar(r, "tras")
        if attr in self.mt:
            return
        if self.bc.perguntavel(attr) and attr not in self.desconhecidos:
            yield from self._perguntar(attr)

    def _snapshot_pilha(self):
        return [{"objetivo": q["attr"], "regra": q["regra"].id, "texto": q["regra"].texto(),
                 "condicao": q["regra"].se[q["cond"]].texto(), "k": q["cond"]} for q in self.pilha]

    def _perguntar(self, attr: str):
        meta = self.bc.atributos.get(attr, {})
        self.pergunta = {"attr": attr, "opcoes": self.bc.valores_possiveis(attr),
                         "tipo_attr": meta.get("tipo", "enum"), "porque": self._snapshot_pilha()}
        self.log.append({"tipo": "pergunta", "attr": attr, "pilha": self.pergunta["porque"]})
        resp = yield {"tipo": "pergunta", **self.pergunta}
        self.pergunta = None
        if resp is JA_RESPONDIDA:
            return
        if resp is None:
            self.desconhecidos.add(attr)
            self.log.append({"tipo": "resposta", "attr": attr, "valor": None})
            return
        self._afirmar(attr, resp, {"origem": "usuario"})
        if self.modo == "misto":
            self.encadear_frente("misto")

    # -------------------------------------------------------------- principal
    def consultar(self):
        """Gerador da consulta. Emite perguntas; termina com um evento 'fim'."""
        if self.modo in ("frente", "misto"):
            self.encadear_frente(self.modo)
        if self.modo in ("tras", "misto"):
            for obj in self.objetivos:
                if obj not in self.mt:
                    yield from self._provar(obj, None, frozenset())
        self.finalizada = True
        yield self.resultado()

    def resultado(self) -> dict:
        objs = self.objetivos or sorted(self.bc.derivaveis() - self.bc.usados_em_condicoes()) or sorted(self.bc.derivaveis())
        return {"tipo": "fim",
                "resultados": [{"attr": o, "valor": self.mt.get(o)} for o in objs],
                "disparos": len(self.disparadas), "fatos": dict(self.mt)}


def executar(bc: BaseConhecimento, modo: str, objetivos=None, respostas=None, fatos=None):
    """Utilitário síncrono (testes/scripts): responde às perguntas com o dicionário
    `respostas` (attr -> valor; ausente = não sei). Devolve (consulta, evento_final)."""
    c = Consulta(bc, modo, objetivos)
    for a, v in (fatos or {}).items():
        c.informar(a, v)
    g = c.consultar()
    ev = next(g)
    while ev["tipo"] == "pergunta":
        ev = g.send((respostas or {}).get(ev["attr"]))
    return c, ev
