"""Módulo BASE DE CONHECIMENTO (fatos + regras SE ... ENTÃO ...) e seu EDITOR.

Nada aqui é específico de domínio: a base é só dados (JSON). Uma aplicação concreta
surge quando alguém cria/carrega uma base.

Representação
-------------
* Fato:      atributo = valor            (ex.: tem_penas = sim)
* Condição:  atributo <op> valor         op ∈ { =, !=, <, <=, >, >= }
* Regra:     id, SE <condições> ENTÃO <conclusões>, prioridade, descrição
* Atributo:  metadados opcionais (rótulo, tipo, valores, pergunta, perguntável)

Sintaxe textual de regra (usada pelo editor):
    R1: SE tem_penas = sim E voa = sim ENTÃO classe = ave
Conectivo entre condições: " E " (maiúsculo, com espaços). Valores com espaços
funcionam normalmente; para valores que contenham " E " use aspas: "pão E vinho".
"""
from __future__ import annotations

import json
import os
import re
import unicodedata
from dataclasses import dataclass, field

OPS = ("<=", ">=", "!=", "=", "<", ">")
TIPOS = ("booleano", "enum", "numero", "texto")


def norm(s) -> str:
    """minúsculas, sem acentos, espaços normalizados."""
    s = unicodedata.normalize("NFD", str(s))
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"\s+", " ", s.lower()).strip()


def _num(x):
    try:
        return float(str(x).replace(",", "."))
    except ValueError:
        return None


def comparar(atual, op, valor) -> bool:
    if op in ("=", "!="):
        # igualdade numérica quando ambos são números, textual normalizada caso contrário
        a, b = _num(atual), _num(valor)
        igual = (a == b) if (a is not None and b is not None) else norm(atual) == norm(valor)
        return igual if op == "=" else not igual
    a, b = _num(atual), _num(valor)
    if a is None or b is None:
        return False
    return {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b}[op]


@dataclass
class Condicao:
    attr: str
    op: str
    valor: str

    def texto(self) -> str:
        v = f'"{self.valor}"' if re.search(r"\sE\s", self.valor) else self.valor
        return f"{self.attr} {self.op} {v}"

    def avaliar(self, mt: dict):
        """True / False, ou None se o atributo ainda é desconhecido."""
        if self.attr not in mt:
            return None
        return comparar(mt[self.attr], self.op, self.valor)

    def to_dict(self):
        return {"attr": self.attr, "op": self.op, "valor": self.valor}


@dataclass
class Regra:
    id: str
    se: list
    entao: list
    descricao: str = ""
    prioridade: int = 0

    def texto(self) -> str:
        return (f"{self.id}: SE " + " E ".join(c.texto() for c in self.se)
                + " ENTÃO " + " E ".join(c.texto() for c in self.entao))

    def to_dict(self):
        return {"id": self.id, "se": [c.to_dict() for c in self.se],
                "entao": [c.to_dict() for c in self.entao],
                "descricao": self.descricao, "prioridade": self.prioridade}


class ErroBase(ValueError):
    pass


# ---------------------------------------------------------------------------
# Leitura/escrita da sintaxe textual de regras
# ---------------------------------------------------------------------------
def _dividir_conectivo(txt: str):
    """Divide por ' E ' respeitando aspas."""
    partes, atual, aspas = [], "", False
    i = 0
    while i < len(txt):
        c = txt[i]
        if c == '"':
            aspas = not aspas
            atual += c
            i += 1
            continue
        if not aspas and txt[i:i + 3] == " E ":
            partes.append(atual)
            atual = ""
            i += 3
            continue
        atual += c
        i += 1
    partes.append(atual)
    return [p.strip() for p in partes if p.strip()]


def parse_condicao(txt: str) -> Condicao:
    m = re.match(r"^\s*([^\s<>=!]+)\s*(<=|>=|!=|=|<|>)\s*(.+?)\s*$", txt)
    if not m:
        raise ErroBase(f"Condição inválida: '{txt}'. Use: atributo = valor (ops: = != < <= > >=)")
    attr, op, valor = m.groups()
    if len(valor) >= 2 and valor[0] == valor[-1] == '"':
        valor = valor[1:-1]
    return Condicao(attr, op, valor)


def parse_regra(txt: str, id_padrao: str = "") -> Regra:
    t = txt.strip()
    m = re.match(r"^\s*([\w.\-]+)\s*:\s*(.*)$", t, flags=re.S)
    rid = id_padrao
    if m and not re.match(r"^\s*SE\b", m.group(1)):
        rid, t = m.group(1), m.group(2)
    m = re.match(r"^\s*SE\s+(.+?)\s+ENT[ÃA]O\s+(.+?)\s*$", t, flags=re.S | re.I)
    if not m:
        raise ErroBase("Regra inválida. Formato: R1: SE a = x E b = y ENTÃO c = z")
    if not rid:
        raise ErroBase("A regra precisa de um identificador (ex.: R1:)")
    se = [parse_condicao(p) for p in _dividir_conectivo(m.group(1))]
    entao = [parse_condicao(p) for p in _dividir_conectivo(m.group(2))]
    for c in entao:
        if c.op != "=":
            raise ErroBase(f"Conclusões devem usar '=' (em '{c.texto()}')")
    if not se or not entao:
        raise ErroBase("A regra precisa de ao menos uma condição e uma conclusão")
    return Regra(rid, se, entao)


# ---------------------------------------------------------------------------
class BaseConhecimento:
    def __init__(self, nome="nova_base", descricao=""):
        self.nome = nome
        self.descricao = descricao
        self.atributos: dict[str, dict] = {}
        self.fatos: dict[str, str] = {}
        self.regras: list[Regra] = []
        self.objetivos: list[str] = []

    # ---- consulta -------------------------------------------------------
    def regra(self, rid):
        return next((r for r in self.regras if r.id == rid), None)

    def derivaveis(self) -> set:
        return {c.attr for r in self.regras for c in r.entao}

    def usados_em_condicoes(self) -> set:
        return {c.attr for r in self.regras for c in r.se}

    def regras_que_concluem(self, attr):
        return [r for r in self.regras if any(c.attr == attr for c in r.entao)]

    def perguntavel(self, attr) -> bool:
        meta = self.atributos.get(attr, {})
        if "perguntavel" in meta:
            return bool(meta["perguntavel"])
        return attr not in self.derivaveis()

    def rotulo(self, attr) -> str:
        return self.atributos.get(attr, {}).get("rotulo") or attr.replace("_", " ")

    def valores_possiveis(self, attr) -> list:
        meta = self.atributos.get(attr, {})
        if meta.get("tipo") == "booleano":
            return ["sim", "nao"]
        if meta.get("valores"):
            return list(meta["valores"])
        vistos = []
        for r in self.regras:
            for c in r.se + r.entao:
                if c.attr == attr and c.op in ("=", "!=") and c.valor not in vistos:
                    vistos.append(c.valor)
        return vistos

    # ---- editor (CRUD) ---------------------------------------------------
    def adicionar_regra(self, texto: str, descricao="", prioridade=0) -> Regra:
        r = parse_regra(texto)
        if self.regra(r.id):
            raise ErroBase(f"Já existe uma regra com id '{r.id}'")
        r.descricao, r.prioridade = descricao, int(prioridade)
        self.regras.append(r)
        self.completar_metadados()
        return r

    def editar_regra(self, rid: str, texto: str, descricao=None, prioridade=None) -> Regra:
        antiga = self.regra(rid)
        if not antiga:
            raise ErroBase(f"Regra '{rid}' não existe")
        nova = parse_regra(texto, id_padrao=rid)
        if nova.id != rid and self.regra(nova.id):
            raise ErroBase(f"Já existe uma regra com id '{nova.id}'")
        nova.descricao = antiga.descricao if descricao is None else descricao
        nova.prioridade = antiga.prioridade if prioridade is None else int(prioridade)
        self.regras[self.regras.index(antiga)] = nova
        self.completar_metadados()
        return nova

    def excluir_regra(self, rid: str):
        r = self.regra(rid)
        if not r:
            raise ErroBase(f"Regra '{rid}' não existe")
        self.regras.remove(r)

    def definir_fato(self, attr: str, valor: str):
        if not re.match(r"^[^\s<>=!]+$", attr):
            raise ErroBase("Nome de atributo inválido (sem espaços ou operadores)")
        self.fatos[attr] = str(valor)
        self.completar_metadados()

    def excluir_fato(self, attr: str):
        if attr not in self.fatos:
            raise ErroBase(f"Fato '{attr}' não existe")
        del self.fatos[attr]

    def definir_atributo(self, attr: str, **meta):
        m = self.atributos.setdefault(attr, {})
        for k, v in meta.items():
            if v in (None, "", []):
                m.pop(k, None)
            else:
                m[k] = v
        if m.get("tipo") and m["tipo"] not in TIPOS:
            raise ErroBase(f"Tipo inválido '{m['tipo']}'. Use: {', '.join(TIPOS)}")

    def completar_metadados(self):
        """Cria metadados mínimos para atributos usados em regras/fatos."""
        todos = set(self.fatos) | {c.attr for r in self.regras for c in r.se + r.entao}
        for a in todos:
            m = self.atributos.setdefault(a, {})
            if "tipo" not in m:
                vals = [c.valor for r in self.regras for c in r.se + r.entao if c.attr == a]
                vals += [self.fatos[a]] if a in self.fatos else []
                ops = [c.op for r in self.regras for c in r.se if c.attr == a]
                if any(o in ("<", ">", "<=", ">=") for o in ops):
                    m["tipo"] = "numero"
                elif vals and all(norm(v) in ("sim", "nao") for v in vals):
                    m["tipo"] = "booleano"
                else:
                    m["tipo"] = "enum"

    # ---- validação -------------------------------------------------------
    def validar(self) -> list:
        """Lista de (nivel, mensagem); nivel ∈ {'erro','aviso'}."""
        out = []
        ids = [r.id for r in self.regras]
        for rid in {i for i in ids if ids.count(i) > 1}:
            out.append(("erro", f"Id de regra repetido: {rid}"))
        der = self.derivaveis()
        for r in self.regras:
            if not r.se or not r.entao:
                out.append(("erro", f"{r.id}: regra sem condição ou sem conclusão"))
            for c in r.se:
                if c.attr not in der and not self.perguntavel(c.attr) and c.attr not in self.fatos:
                    out.append(("aviso", f"{r.id}: '{c.attr}' não é perguntável, nem derivável, nem fato — a regra nunca será satisfeita"))
            for c in r.se + r.entao:
                meta = self.atributos.get(c.attr, {})
                vals = meta.get("valores")
                if vals and c.op in ("=", "!=") and norm(c.valor) not in [norm(v) for v in vals]:
                    out.append(("aviso", f"{r.id}: valor '{c.valor}' não está entre os valores declarados de '{c.attr}'"))
        for o in self.objetivos:
            if o not in der and not self.perguntavel(o):
                out.append(("aviso", f"Objetivo '{o}' não é concluído por nenhuma regra"))
        # ciclos no grafo de dependência atributo(condição) -> atributo(conclusão)
        dep = {}
        for r in self.regras:
            for c in r.entao:
                dep.setdefault(c.attr, set()).update(x.attr for x in r.se)
        estado = {}

        def dfs(a, pilha):
            estado[a] = 1
            for b in dep.get(a, ()):
                if estado.get(b) == 1:
                    out.append(("aviso", f"Ciclo de dependência: {' → '.join(pilha + [a, b])}"))
                elif b not in estado:
                    dfs(b, pilha + [a])
            estado[a] = 2

        for a in list(dep):
            if a not in estado:
                dfs(a, [])
        # regras idênticas em premissas e conclusão contraditória
        for i, r1 in enumerate(self.regras):
            for r2 in self.regras[i + 1:]:
                s1 = {(c.attr, c.op, norm(c.valor)) for c in r1.se}
                s2 = {(c.attr, c.op, norm(c.valor)) for c in r2.se}
                if s1 == s2:
                    for c1 in r1.entao:
                        for c2 in r2.entao:
                            if c1.attr == c2.attr and norm(c1.valor) != norm(c2.valor):
                                out.append(("erro", f"{r1.id} e {r2.id}: mesmas condições, conclusões contraditórias ({c1.texto()} / {c2.texto()})"))
        return out

    # ---- persistência ----------------------------------------------------
    def to_dict(self):
        return {"nome": self.nome, "descricao": self.descricao, "objetivos": self.objetivos,
                "atributos": self.atributos, "fatos": self.fatos,
                "regras": [r.to_dict() for r in self.regras]}

    @classmethod
    def from_dict(cls, d: dict) -> "BaseConhecimento":
        bc = cls(d.get("nome", "base"), d.get("descricao", ""))
        bc.objetivos = list(d.get("objetivos", []))
        bc.atributos = {k: dict(v) for k, v in d.get("atributos", {}).items()}
        bc.fatos = {k: str(v) for k, v in d.get("fatos", {}).items()}
        for rd in d.get("regras", []):
            if "texto" in rd:
                r = parse_regra(rd["texto"])
            else:
                r = Regra(rd["id"], [Condicao(**c) for c in rd["se"]],
                          [Condicao(**c) for c in rd["entao"]])
            r.descricao = rd.get("descricao", "")
            r.prioridade = int(rd.get("prioridade", 0))
            bc.regras.append(r)
        bc.completar_metadados()
        return bc

    def salvar(self, pasta: str):
        os.makedirs(pasta, exist_ok=True)
        with open(os.path.join(pasta, f"{self.nome}.json"), "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)

    @classmethod
    def carregar(cls, caminho: str) -> "BaseConhecimento":
        with open(caminho, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))
