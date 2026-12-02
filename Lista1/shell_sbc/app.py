"""Servidor web do shell (módulo de INTERFACE gráfica + API do EDITOR).

Executar:   python3 app.py          (abre em http://127.0.0.1:5000)
Bases:      pasta ./bases (um .json por base de conhecimento)
"""
from __future__ import annotations

import json
import os
import re
import uuid

from flask import Flask, jsonify, request, send_from_directory

import dialogo
from base_conhecimento import BaseConhecimento, ErroBase
from motor_inferencia import ErroConsulta, MODOS

AQUI = os.path.dirname(os.path.abspath(__file__))
PASTA_BASES = os.environ.get("SBC_BASES", os.path.join(AQUI, "bases"))

app = Flask(__name__, static_folder=os.path.join(AQUI, "static"), static_url_path="/static")
SESSOES: dict[str, dialogo.Sessao] = {}


# ----------------------------------------------------------------------- utilidades
def nome_valido(nome: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_\-]{1,60}", nome or ""))


def caminho(nome: str) -> str:
    if not nome_valido(nome):
        raise ErroBase("Nome de base inválido (use letras, números, _ e -)")
    return os.path.join(PASTA_BASES, f"{nome}.json")


def carregar(nome: str) -> BaseConhecimento:
    p = caminho(nome)
    if not os.path.exists(p):
        raise ErroBase(f"Base '{nome}' não existe")
    return BaseConhecimento.carregar(p)


def resposta_base(bc: BaseConhecimento):
    return {"base": bc.to_dict(),
            "regras_texto": {r.id: r.texto() for r in bc.regras},
            "validacao": [{"nivel": n, "msg": m} for n, m in bc.validar()],
            "derivaveis": sorted(bc.derivaveis())}


@app.errorhandler(ErroBase)
def erro_base(e):
    return jsonify({"erro": str(e)}), 400


@app.errorhandler(ErroConsulta)
def erro_consulta(e):
    return jsonify({"erro": str(e)}), 400


@app.errorhandler(Exception)
def erro_geral(e):
    from werkzeug.exceptions import HTTPException
    if isinstance(e, HTTPException):
        return jsonify({"erro": e.description}), e.code
    app.logger.exception(e)
    return jsonify({"erro": f"Erro interno: {e}"}), 500


def sessao() -> dialogo.Sessao:
    sid = request.headers.get("X-Sessao", "")
    s = SESSOES.get(sid)
    if not s:
        raise ErroConsulta("Nenhuma consulta em andamento. Inicie uma na aba Consulta.")
    return s


# ---------------------------------------------------------------------------- páginas
@app.get("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


# ------------------------------------------------------------------ editor: bases
@app.get("/api/bases")
def listar_bases():
    os.makedirs(PASTA_BASES, exist_ok=True)
    out = []
    for f in sorted(os.listdir(PASTA_BASES)):
        if f.endswith(".json"):
            try:
                bc = BaseConhecimento.carregar(os.path.join(PASTA_BASES, f))
                out.append({"nome": f[:-5], "descricao": bc.descricao, "n_regras": len(bc.regras),
                            "objetivos": bc.objetivos,
                            "atributos_entrada": sorted(a for a in bc.atributos if bc.perguntavel(a))})
            except Exception as e:  # base corrompida não derruba a lista
                out.append({"nome": f[:-5], "descricao": f"(erro ao ler: {e})", "n_regras": 0, "objetivos": []})
    return jsonify(out)


@app.post("/api/bases")
def criar_base():
    d = request.get_json(force=True)
    nome = d.get("nome", "")
    if os.path.exists(caminho(nome)):
        raise ErroBase(f"Já existe a base '{nome}'")
    if "base" in d:                      # importação de JSON
        dados = dict(d["base"])
        dados["nome"] = nome
        bc = BaseConhecimento.from_dict(dados)
    else:
        bc = BaseConhecimento(nome, d.get("descricao", ""))
    bc.salvar(PASTA_BASES)
    return jsonify(resposta_base(bc)), 201


@app.get("/api/bases/<nome>")
def ler_base(nome):
    return jsonify(resposta_base(carregar(nome)))


@app.delete("/api/bases/<nome>")
def excluir_base(nome):
    carregar(nome)
    os.remove(caminho(nome))
    return jsonify({"ok": True})


@app.put("/api/bases/<nome>")
def salvar_base_inteira(nome):
    d = request.get_json(force=True)
    d["nome"] = nome
    bc = BaseConhecimento.from_dict(d)
    bc.salvar(PASTA_BASES)
    return jsonify(resposta_base(bc))


def _editar(nome, fn):
    bc = carregar(nome)
    fn(bc)
    bc.salvar(PASTA_BASES)
    return jsonify(resposta_base(bc))


@app.put("/api/bases/<nome>/info")
def editar_info(nome):
    d = request.get_json(force=True)

    def f(bc):
        bc.descricao = d.get("descricao", bc.descricao)
        if "objetivos" in d:
            bc.objetivos = [o.strip() for o in d["objetivos"] if o.strip()]
    return _editar(nome, f)


@app.post("/api/bases/<nome>/regras")
def adicionar_regra(nome):
    d = request.get_json(force=True)
    return _editar(nome, lambda bc: bc.adicionar_regra(d.get("texto", ""), d.get("descricao", ""),
                                                       d.get("prioridade", 0)))


@app.put("/api/bases/<nome>/regras/<rid>")
def editar_regra(nome, rid):
    d = request.get_json(force=True)
    return _editar(nome, lambda bc: bc.editar_regra(rid, d.get("texto", ""), d.get("descricao"),
                                                    d.get("prioridade")))


@app.delete("/api/bases/<nome>/regras/<rid>")
def excluir_regra(nome, rid):
    return _editar(nome, lambda bc: bc.excluir_regra(rid))


@app.put("/api/bases/<nome>/fatos/<attr>")
def definir_fato(nome, attr):
    d = request.get_json(force=True)
    return _editar(nome, lambda bc: bc.definir_fato(attr, d.get("valor", "")))


@app.delete("/api/bases/<nome>/fatos/<attr>")
def excluir_fato(nome, attr):
    return _editar(nome, lambda bc: bc.excluir_fato(attr))


@app.put("/api/bases/<nome>/atributos/<attr>")
def editar_atributo(nome, attr):
    d = request.get_json(force=True)

    def f(bc):
        valores = d.get("valores")
        if isinstance(valores, str):
            valores = [v.strip() for v in valores.split(",") if v.strip()]
        bc.definir_atributo(attr, rotulo=d.get("rotulo"), tipo=d.get("tipo"), pergunta=d.get("pergunta"),
                            valores=valores)
        if "perguntavel" in d:
            if d["perguntavel"] is None:
                bc.atributos[attr].pop("perguntavel", None)
            else:
                bc.atributos[attr]["perguntavel"] = bool(d["perguntavel"])
    return _editar(nome, f)


# -------------------------------------------------------------------------- consulta
@app.post("/api/consulta/iniciar")
def iniciar():
    d = request.get_json(force=True)
    bc = carregar(d.get("base", ""))
    modo = d.get("modo", "tras")
    if modo not in MODOS:
        raise ErroConsulta(f"Modo inválido: {modo}")
    obj = d.get("objetivo") or None
    erros = [m for n, m in bc.validar() if n == "erro"]
    if erros:
        raise ErroBase(f"A base tem erros e não pode ser consultada: {erros[0]}")
    antiga = request.headers.get("X-Sessao", "")
    SESSOES.pop(antiga, None)
    s = dialogo.Sessao(bc, modo, obj)
    sid = uuid.uuid4().hex
    SESSOES[sid] = s
    msgs = s.iniciar()
    return jsonify({"sessao": sid, "mensagens": msgs, "estado": s.estado()})


@app.post("/api/consulta/mensagem")
def mensagem():
    s = sessao()
    texto = (request.get_json(force=True).get("texto") or "").strip()
    if not texto:
        raise ErroConsulta("Mensagem vazia")
    if re.match(r"^(reiniciar|recomecar|recomeçar|nova consulta)\b", texto.lower()):
        bc, modo = s.bc, s.modo
        obj = s.c.objetivos[0] if s.c.objetivos and len(s.c.objetivos) == 1 else None
        novo = dialogo.Sessao(carregar(bc.nome), modo, obj)
        sid = request.headers.get("X-Sessao", "")
        SESSOES[sid] = novo
        return jsonify({"mensagens": novo.iniciar(), "estado": novo.estado(), "reiniciada": True})
    return jsonify({"mensagens": s.mensagem(texto), "estado": s.estado()})


@app.post("/api/consulta/fatos")
def fatos():
    s = sessao()
    d = request.get_json(force=True).get("fatos", {})
    d = {a: v for a, v in d.items() if v not in (None, "")}
    return jsonify({"mensagens": s.informar_fatos(d), "estado": s.estado()})


@app.post("/api/consulta/inferir")
def inferir():
    s = sessao()
    return jsonify({"mensagens": s.inferir(), "estado": s.estado()})


@app.get("/api/consulta/estado")
def estado():
    return jsonify(sessao().estado())


@app.get("/api/consulta/como")
def como():
    attr = request.args.get("attr", "")
    return jsonify(sessao().como(attr))


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
