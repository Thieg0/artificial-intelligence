"""Controlador do DIÁLOGO: liga a interface (linguagem natural) ao engenho e à explicação.

Uma Sessao = uma consulta em andamento sobre uma base. Não depende de Flask, então
pode ser testada e reaproveitada (terminal, web, bot...).
"""
from __future__ import annotations

import explicacao
import interface_nl as nl
from base_conhecimento import BaseConhecimento
from motor_inferencia import Consulta, ErroConsulta, JA_RESPONDIDA


def msg(tipo: str, texto: str, opcoes=None, attr=None) -> dict:
    d = {"autor": "sistema", "tipo": tipo, "texto": texto}
    if opcoes is not None:
        d["opcoes"] = opcoes
    if attr:
        d["attr"] = attr
    return d


class Sessao:
    def __init__(self, bc: BaseConhecimento, modo: str, objetivo: str | None = None):
        objs = [objetivo] if objetivo else None
        self.bc = bc
        self.c = Consulta(bc, modo, objs)
        self.modo = modo
        self.gen = None
        self.evento = None
        self._cursor = 0          # posição já relatada em c.log

    # ------------------------------------------------------------------ início
    def iniciar(self) -> list:
        out = []
        if self.modo == "frente":
            out.append(msg("info", "Encadeamento para frente: conte-me o que você sabe (em frases ou pelo "
                           "formulário ao lado). A cada informação eu deduzo tudo o que for possível."))
            out += self._relatar_disparos(self.c.encadear_frente("frente"))
            out += self._resultados_parciais()
            return out
        nome = {"tras": "para trás (guiado por objetivo)", "misto": "misto (frente + trás)"}[self.modo]
        alvo = ", ".join(self.bc.rotulo(o) for o in self.c.objetivos)
        out.append(msg("info", f"Encadeamento {nome}. Objetivo: {alvo}. Responda às perguntas; "
                       "a qualquer momento pergunte «por quê?»."))
        self.gen = self.c.consultar()
        self.evento = next(self.gen)
        out += self._emitir()
        return out

    # ------------------------------------------------------------------ saída
    def _relatar_disparos(self, disparos=None) -> list:
        """Mensagens 'Deduzi ...' para os disparos ainda não relatados."""
        out = []
        for e in self.c.log[self._cursor:]:
            if e["tipo"] == "disparo" and e["conclusoes"]:
                concl = "; ".join(f"{self.bc.rotulo(a)} = {nl.exibir_valor(self.bc, a, v)}" for a, v in e["conclusoes"])
                out.append(msg("deducao", f"Deduzi {concl} (regra {e['regra']}).", attr=e["conclusoes"][0][0]))
            elif e["tipo"] == "conflito":
                out.append(msg("aviso", f"A regra {e['regra']} propunha {e['attr']} = {e['proposto']}, "
                               f"mas já considerei {e['attr']} = {e['mantido']}."))
        self._cursor = len(self.c.log)
        return out

    def _resultados_parciais(self) -> list:
        res = self.c.resultado()["resultados"]
        achados = [r for r in res if r["valor"] is not None]
        if not achados:
            return []
        txt = "\n".join(nl.frase_conclusao(self.bc, r["attr"], r["valor"]) for r in achados)
        return [msg("resultado", txt)]

    def _emitir(self) -> list:
        out = self._relatar_disparos()
        ev = self.evento
        if ev["tipo"] == "pergunta":
            p = nl.pergunta_para(self.bc, ev["attr"])
            texto = p["texto"]
            opcoes = [o for o in p["opcoes"]]
            out.append(msg("pergunta", texto, opcoes=opcoes, attr=ev["attr"]))
        else:
            res = ev["resultados"]
            linhas = [nl.frase_conclusao(self.bc, r["attr"], r["valor"]) for r in res]
            out.append(msg("resultado", "\n".join(linhas)))
            out.append(msg("info", "Digite «como?» para ver como cheguei a isso, «por que não …?» para saber "
                           "o que impediu uma conclusão, ou «reiniciar»."))
        return out

    def _avancar(self, resposta) -> list:
        try:
            self.evento = self.gen.send(resposta)
        except StopIteration:
            self.evento = self.c.resultado()
        return self._emitir()

    # --------------------------------------------------------------- mensagens
    def mensagem(self, texto: str) -> list:
        intent = nl.classificar(self.bc, texto)
        i = intent["intencao"]
        if i == "ajuda":
            return [msg("info", nl.AJUDA)]
        if i == "fatos":
            return [msg("info", self._texto_fatos())]
        if i == "por_que":
            if not self.c.pergunta:
                return [msg("info", "Não há pergunta em andamento para explicar. Use «como?» para ver "
                            "como cheguei a uma conclusão.")]
            return [msg("explicacao", explicacao.por_que(self.c))]
        if i == "como":
            return self._como(intent.get("attr"))
        if i == "por_que_nao":
            attr = intent.get("attr") or (self.c.objetivos[0] if self.c.objetivos else None)
            if not attr:
                return [msg("info", "Sobre qual atributo? Ex.: «por que não animal?»")]
            return [msg("explicacao", explicacao.por_que_nao(self.c, attr))]
        return self._dado(texto)

    def _como(self, attr) -> list:
        if not attr:
            conhecidos = [o for o in self.c.objetivos if o in self.c.mt]
            if conhecidos:
                attr = conhecidos[0]
            else:
                derivados = [a for a, p in self.c.prov.items() if p["origem"] == "regra"]
                if not derivados:
                    return [msg("info", "Ainda não concluí nada. Sobre qual atributo você quer saber? Ex.: «como classe?»")]
                attr = max(derivados, key=lambda a: self.c.prov[a]["ordem"])
        return [msg("explicacao", explicacao.como_texto(self.c, attr))]

    def _texto_fatos(self) -> str:
        if not self.c.mt:
            return "Ainda não sei nada."
        linhas = [f"• {self.bc.rotulo(a)} = {nl.exibir_valor(self.bc, a, v)}"
                  for a, v in self.c.mt.items()]
        return "Até agora sei:\n" + "\n".join(linhas)

    def _registrar(self, fatos: dict) -> tuple:
        ok, erros = [], []
        for a, v in fatos.items():
            try:
                self.c.informar(a, v)
                ok.append((a, v))
            except ErroConsulta as e:
                erros.append(str(e))
        return ok, erros

    def _dado(self, texto: str) -> list:
        # --- modo para frente: tudo que o usuário diz são fatos
        if self.modo == "frente":
            fatos, avisos = nl.extrair_fatos(self.bc, texto)
            if not fatos:
                return [msg("info", "Não identifiquei nenhum fato nessa frase. Tente algo como "
                            "«atributo = valor» ou use o formulário ao lado.")]
            return self.informar_fatos(fatos, avisos)
        if self.c.finalizada:
            return [msg("info", "A consulta terminou. Digite «reiniciar» para começar outra, ou "
                        "«como?» para ver a explicação.")]
        # --- trás/misto: resposta à pergunta pendente (ou frase com vários fatos)
        attr = self.c.pergunta["attr"]
        fatos, avisos = nl.extrair_fatos(self.bc, texto)
        if len(fatos) >= 2 or (fatos and attr not in fatos):
            return self._registrar_e_continuar(fatos, avisos, attr)
        r = nl.interpretar_resposta(self.bc, attr, texto)
        if r["estado"] == "valor":
            return self._avancar(r["valor"])
        if r["estado"] == "nao_sei":
            return [msg("info", f"Ok, «{self.bc.rotulo(attr)}» fica desconhecido.")] + self._avancar(None)
        if fatos:
            return self._registrar_e_continuar(fatos, avisos, attr)
        p = nl.pergunta_para(self.bc, attr)
        return [msg("aviso", r["msg"]), msg("pergunta", p["texto"], opcoes=p["opcoes"], attr=attr)]

    def _registrar_e_continuar(self, fatos: dict, avisos: list, attr: str) -> list:
        """O usuário deu mais de um fato numa frase: registra todos e segue."""
        ok, erros = self._registrar(fatos)
        out = []
        if ok:
            out.append(msg("info", "Anotado: " + "; ".join(
                f"{self.bc.rotulo(a)} = {nl.exibir_valor(self.bc, a, v)}" for a, v in ok) + "."))
        out += [msg("aviso", e) for e in erros]
        out += [msg("aviso", a) for a in avisos]
        if self.modo == "misto":
            self.c.encadear_frente("misto")
        if attr in self.c.mt:
            return out + self._avancar(JA_RESPONDIDA)
        p = nl.pergunta_para(self.bc, attr)
        out.append(msg("pergunta", p["texto"], opcoes=p["opcoes"], attr=attr))
        return out

    # ----------------------------------------------------------- modo "frente"
    def informar_fatos(self, fatos: dict, avisos=None) -> list:
        ok, erros = self._registrar(fatos)
        out = []
        if ok:
            out.append(msg("info", "Anotado: " + "; ".join(
                f"{self.bc.rotulo(a)} = {nl.exibir_valor(self.bc, a, v)}" for a, v in ok) + "."))
        out += [msg("aviso", e) for e in erros]
        out += [msg("aviso", a) for a in (avisos or [])]
        if self.modo in ("frente", "misto"):
            self.c.encadear_frente(self.modo)
        out += self._relatar_disparos()
        if self.modo == "frente":
            out += self._resultados_parciais()
        return out

    def inferir(self) -> list:
        """Botão 'Inferir' (modo para frente): satura e resume."""
        self.c.encadear_frente("frente")
        out = self._relatar_disparos()
        out += self._resultados_parciais() or [msg("info", "Com o que sei até agora, não consegui concluir nenhum objetivo.")]
        return out

    # ------------------------------------------------------------------ estado
    def estado(self) -> dict:
        fatos = []
        for a, p in sorted(self.c.prov.items(), key=lambda kv: kv[1]["ordem"]):
            if a not in self.c.mt:
                continue
            fatos.append({"attr": a, "rotulo": self.bc.rotulo(a),
                          "valor": nl.exibir_valor(self.bc, a, self.c.mt[a]),
                          "origem": p["origem"], "regra": p.get("regra")})
        entradas = []
        if self.modo == "frente":
            for a in sorted(x for x in (set(self.bc.atributos) | self.bc.usados_em_condicoes())
                            if self.bc.perguntavel(x)):
                p = nl.pergunta_para(self.bc, a)
                entradas.append({"attr": a, "rotulo": self.bc.rotulo(a),
                                 "tipo": p["tipo_attr"],
                                 "opcoes": [o["rotulo"] if o["valor"] is None else o["valor"]
                                            for o in p["opcoes"] if o["valor"] is not None],
                                 "atual": self.c.mt.get(a)})
        return {"modo": self.modo, "objetivos": self.c.objetivos, "fatos": fatos,
                "trilha": explicacao.trilha(self.c), "finalizada": self.c.finalizada,
                "pergunta": ({"attr": self.c.pergunta["attr"]} if self.c.pergunta else None),
                "entradas": entradas, "disparadas": sorted(self.c.disparadas)}

    def como(self, attr: str) -> dict:
        return {"arvore": explicacao.como(self.c, attr), "texto": explicacao.como_texto(self.c, attr)}
