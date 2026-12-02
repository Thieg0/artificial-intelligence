"use strict";
/* Interface do shell SBC: aba Consulta (diálogo + explicação) e aba Editor da base. */

const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

function el(tag, props = {}, ...filhos) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "class") e.className = v;
    else if (k === "on") for (const [ev, fn] of Object.entries(v)) e.addEventListener(ev, fn);
    else if (k === "text") e.textContent = v;
    else if (v !== null && v !== undefined && v !== false) e.setAttribute(k, v === true ? "" : v);
  }
  for (const f of filhos.flat()) if (f !== null && f !== undefined) e.append(f.nodeType ? f : document.createTextNode(f));
  return e;
}

let sessao = null;
function toast(texto, erro = false) {
  const t = $("#toast");
  t.textContent = texto;
  t.className = "mostra" + (erro ? " erro" : "");
  clearTimeout(toast._t);
  toast._t = setTimeout(() => (t.className = ""), erro ? 5000 : 2200);
}

async function api(caminho, metodo = "GET", corpo = null) {
  const opc = { method: metodo, headers: { "Content-Type": "application/json" } };
  if (sessao) opc.headers["X-Sessao"] = sessao;
  if (corpo !== null) opc.body = JSON.stringify(corpo);
  const r = await fetch(caminho, opc);
  let dados = {};
  try { dados = await r.json(); } catch (_) { /* resposta sem corpo */ }
  if (!r.ok) throw new Error(dados.erro || `Erro ${r.status}`);
  return dados;
}
const tentar = (fn) => async (...a) => { try { await fn(...a); } catch (e) { toast(e.message, true); } };

/* ------------------------------ abas ------------------------------ */
$$(".aba").forEach((b) => b.addEventListener("click", () => {
  $$(".aba").forEach((x) => x.classList.toggle("ativa", x === b));
  $$(".painel").forEach((p) => p.classList.toggle("escondido", p.id !== "aba-" + b.dataset.aba));
  if (b.dataset.aba === "editor") carregarListaEditor();
  if (b.dataset.aba === "consulta") carregarBases();
}));

/* =============================== CONSULTA =============================== */
let BASES = [];

const carregarBases = tentar(async () => {
  BASES = await api("/api/bases");
  const sel = $("#sel-base"), atual = sel.value;
  sel.replaceChildren(...BASES.map((b) => el("option", { value: b.nome, text: b.nome })));
  if (BASES.some((b) => b.nome === atual)) sel.value = atual;
  atualizarCamposConsulta();
});

function atualizarCamposConsulta() {
  const b = BASES.find((x) => x.nome === $("#sel-base").value);
  $("#desc-base").textContent = b ? b.descricao : "";
  const so = $("#sel-objetivo");
  so.replaceChildren(...(b ? b.objetivos : []).map((o) => el("option", { value: o, text: o })));
  const modo = $("#sel-modo").value;
  $("#lab-objetivo").classList.toggle("escondido", modo === "frente");
}
$("#sel-base").addEventListener("change", atualizarCamposConsulta);
$("#sel-modo").addEventListener("change", atualizarCamposConsulta);

function mostrarMensagens(msgs) {
  const chat = $("#chat");
  $(".vazio", chat)?.remove();
  // opções (botões) só na última pergunta: remove as anteriores
  if (msgs.some((m) => m.tipo === "pergunta")) $$(".opcoes", chat).forEach((o) => o.remove());
  for (const m of msgs) {
    const caixa = el("div", { class: "msg " + m.tipo }, m.texto);
    if (m.opcoes && m.opcoes.length) {
      caixa.append(el("div", { class: "opcoes" }, m.opcoes.map((o) => el("button", {
        type: "button", class: o.valor === null ? "nao-sei" : "",
        on: { click: () => enviar(o.valor === null ? "não sei" : o.valor) },
      }, o.rotulo))));
    }
    chat.append(caixa);
  }
  chat.scrollTop = chat.scrollHeight;
}

function eco(texto) { mostrarMensagens([{ tipo: "usuario", texto }]); }

$("#btn-iniciar").addEventListener("click", tentar(async () => {
  const modo = $("#sel-modo").value;
  const corpo = { base: $("#sel-base").value, modo, objetivo: modo === "frente" ? null : $("#sel-objetivo").value };
  const r = await api("/api/consulta/iniciar", "POST", corpo);
  sessao = r.sessao;
  $("#chat").replaceChildren();
  $("#mini-como").replaceChildren(el("p", { class: "muted" }, "Clique em «como?» ao lado de um fato deduzido."));
  $("#entrada").disabled = false;
  $("#form-msg button").disabled = false;
  mostrarMensagens(r.mensagens);
  mostrarEstado(r.estado);
  $("#entrada").focus();
}));

async function enviar(texto) {
  if (!sessao) return toast("Inicie uma consulta primeiro.", true);
  eco(texto);
  try {
    const r = await api("/api/consulta/mensagem", "POST", { texto });
    if (r.reiniciada) $("#chat").replaceChildren();
    mostrarMensagens(r.mensagens);
    mostrarEstado(r.estado);
  } catch (e) { mostrarMensagens([{ tipo: "aviso", texto: e.message }]); }
}

$("#form-msg").addEventListener("submit", (ev) => {
  ev.preventDefault();
  const i = $("#entrada"), t = i.value.trim();
  if (!t) return;
  i.value = "";
  enviar(t);
});

/* ----- painel lateral ----- */
$$(".mini").forEach((b) => b.addEventListener("click", () => ativarMini(b.dataset.mini)));
function ativarMini(nome) {
  $$(".mini").forEach((x) => x.classList.toggle("ativa", x.dataset.mini === nome));
  $$(".mini-corpo").forEach((c) => c.classList.toggle("escondido", c.id !== "mini-" + nome));
}

function mostrarEstado(est) {
  // fatos
  const fatos = $("#mini-fatos");
  if (!est.fatos.length) fatos.replaceChildren(el("p", { class: "muted" }, "Nenhum fato ainda."));
  else fatos.replaceChildren(...est.fatos.map((f) => el("div", { class: "fato" },
    el("span", {}, el("b", {}, f.rotulo), " = ", f.valor),
    el("span", {},
      el("span", { class: "selo " + (f.origem === "regra" ? "regra" : "") },
        f.origem === "regra" ? f.regra : f.origem === "usuario" ? "você" : "base"),
      f.origem === "regra" ? [" ", el("button", { type: "button", on: { click: () => verComo(f.attr) } }, "como?")] : null))));
  // trilha
  const tr = $("#mini-trilha");
  tr.replaceChildren(...(est.trilha.length ? est.trilha.map((t) => el("div", { class: "trilha-item " + t.tipo }, t.texto))
    : [el("p", { class: "muted" }, "Sem eventos ainda.")]));
  // formulário de entradas (modo frente)
  const card = $("#card-entradas");
  card.classList.toggle("escondido", est.modo !== "frente");
  if (est.modo === "frente") montarEntradas(est.entradas);
}

const tentarVerComo = tentar(async (attr) => {
  const r = await api("/api/consulta/como?attr=" + encodeURIComponent(attr));
  const alvo = $("#mini-como");
  function no(n) {
    const rot = n.attr + " = " + n.valor;
    const origem = n.origem === "usuario" ? "informado por você" : n.origem === "base" ? "fato da base"
      : "pela regra " + n.regra;
    return el("li", {}, el("b", {}, rot), " — ", origem,
      n.regra_texto ? el("span", { class: "regra-txt" }, n.regra_texto) : null,
      n.filhos.length ? el("ul", {}, n.filhos.map(no)) : null);
  }
  alvo.replaceChildren(el("div", { class: "arvore" }, el("ul", {}, no(r.arvore))));
  ativarMini("como");
});
function verComo(attr) { tentarVerComo(attr); }

function montarEntradas(entradas) {
  const form = $("#form-entradas");
  const focado = document.activeElement && form.contains(document.activeElement);
  if (focado) return; // não recria enquanto o usuário escolhe
  form.replaceChildren(...entradas.map((e) => {
    const campo = e.opcoes.length
      ? el("select", { "data-attr": e.attr }, el("option", { value: "" }, "—"),
          e.opcoes.map((o) => el("option", { value: o }, o)))
      : el("input", { type: "text", "data-attr": e.attr, placeholder: e.tipo === "numero" ? "número" : "" });
    if (e.atual !== null && e.atual !== undefined) campo.value = e.atual;
    return el("label", {}, e.rotulo, campo);
  }));
}
function coletarEntradas() {
  const out = {};
  $$("#form-entradas [data-attr]").forEach((c) => { if (c.value !== "") out[c.dataset.attr] = c.value; });
  return out;
}
$("#btn-informar").addEventListener("click", tentar(async () => {
  const r = await api("/api/consulta/fatos", "POST", { fatos: coletarEntradas() });
  mostrarMensagens(r.mensagens); mostrarEstado(r.estado);
}));
$("#btn-inferir").addEventListener("click", tentar(async () => {
  const f = coletarEntradas();
  if (Object.keys(f).length) await api("/api/consulta/fatos", "POST", { fatos: f }).then((r) => mostrarMensagens(r.mensagens));
  const r = await api("/api/consulta/inferir", "POST", {});
  mostrarMensagens(r.mensagens); mostrarEstado(r.estado);
}));

/* =============================== EDITOR =============================== */
let EDIT = null; // {nome, base, regras_texto, validacao}

const carregarListaEditor = tentar(async () => {
  BASES = await api("/api/bases");
  const sel = $("#ed-base"), atual = sel.value;
  sel.replaceChildren(el("option", { value: "" }, "— selecione —"), ...BASES.map((b) => el("option", { value: b.nome, text: b.nome })));
  if (BASES.some((b) => b.nome === atual)) sel.value = atual;
  if (sel.value) await abrirBase(sel.value); else mostrarEditor(null);
});

async function abrirBase(nome) { mostrarEditor(await api("/api/bases/" + encodeURIComponent(nome))); }
$("#ed-base").addEventListener("change", tentar(async (e) => {
  if (e.target.value) await abrirBase(e.target.value); else mostrarEditor(null);
}));

function mostrarEditor(dados) {
  EDIT = dados;
  $("#ed-corpo").classList.toggle("escondido", !dados);
  $("#ed-vazio").classList.toggle("escondido", !!dados);
  if (!dados) return;
  const b = dados.base;
  $("#ed-desc").value = b.descricao || "";
  $("#ed-obj").value = (b.objetivos || []).join(", ");
  // validação
  const v = $("#ed-valid");
  v.replaceChildren(...(dados.validacao.length
    ? dados.validacao.map((x) => el("li", { class: x.nivel }, x.msg))
    : [el("li", { class: "ok" }, "✓ Nenhum problema encontrado.")]));
  // regras
  $("#ed-regras").replaceChildren(...b.regras.map((r) => {
    const ta = el("textarea", { rows: 2, "aria-label": "Regra " + r.id }); ta.value = dados.regras_texto[r.id];
    const pr = el("input", { type: "number", title: "Prioridade", "aria-label": "Prioridade de " + r.id }); pr.value = r.prioridade;
    const ds = el("input", { type: "text", placeholder: "descrição", "aria-label": "Descrição de " + r.id }); ds.value = r.descricao || "";
    return el("div", { class: "regra" }, ta, pr,
      el("div", { class: "meta" }, ds,
        el("button", { on: { click: salvarRegra(r.id, ta, pr, ds) } }, "Salvar"),
        el("button", { class: "perigo", on: { click: excluirRegra(r.id) } }, "Excluir")));
  }));
  if (!b.regras.length) $("#ed-regras").replaceChildren(el("p", { class: "muted" }, "Nenhuma regra ainda."));
  // fatos
  const fatos = Object.entries(b.fatos);
  $("#ed-fatos").replaceChildren(...(fatos.length ? fatos.map(([a, val]) => el("div", { class: "fato-ed" },
    el("span", {}, a + " = " + val),
    el("button", { class: "perigo", on: { click: tentar(async () => {
      mostrarEditor(await api(`/api/bases/${EDIT.base.nome}/fatos/${encodeURIComponent(a)}`, "DELETE")); }) } }, "remover")))
    : [el("p", { class: "muted" }, "Nenhum fato fixo.")]));
  // atributos
  const der = new Set(dados.derivaveis);
  $("#ed-attrs").replaceChildren(...Object.entries(b.atributos).sort().map(([a, m]) => {
    const rot = el("input", { type: "text", placeholder: "rótulo", "aria-label": "Rótulo de " + a }); rot.value = m.rotulo || "";
    const tipo = el("select", { "aria-label": "Tipo de " + a }, ["booleano", "enum", "numero", "texto"].map((t) => el("option", { value: t }, t)));
    tipo.value = m.tipo || "enum";
    const vals = el("input", { type: "text", placeholder: "valores possíveis (vírgula)", "aria-label": "Valores de " + a }); vals.value = (m.valores || []).join(", ");
    const perg = el("input", { type: "text", placeholder: "texto da pergunta", "aria-label": "Pergunta de " + a }); perg.value = m.pergunta || "";
    const pq = el("select", { "aria-label": "Perguntável: " + a },
      el("option", { value: "" }, der.has(a) ? "perguntável: não (derivado)" : "perguntável: sim (entrada)"),
      el("option", { value: "true" }, "perguntável: sim"), el("option", { value: "false" }, "perguntável: não"));
    pq.value = m.perguntavel === undefined ? "" : String(m.perguntavel);
    return el("div", { class: "attr-ed" }, el("div", { class: "nome" }, a), rot, tipo, vals, pq,
      el("div", { class: "largo" }, perg),
      el("button", { class: "largo", on: { click: tentar(async () => {
        mostrarEditor(await api(`/api/bases/${EDIT.base.nome}/atributos/${encodeURIComponent(a)}`, "PUT", {
          rotulo: rot.value, tipo: tipo.value, valores: vals.value, pergunta: perg.value,
          perguntavel: pq.value === "" ? null : pq.value === "true" }));
        toast("Atributo salvo"); }) } }, "Salvar atributo"));
  }));
}

const salvarRegra = (id, ta, pr, ds) => tentar(async () => {
  mostrarEditor(await api(`/api/bases/${EDIT.base.nome}/regras/${encodeURIComponent(id)}`, "PUT",
    { texto: ta.value, prioridade: Number(pr.value || 0), descricao: ds.value }));
  toast("Regra " + id + " salva");
});
const excluirRegra = (id) => tentar(async () => {
  if (!confirm("Excluir a regra " + id + "?")) return;
  mostrarEditor(await api(`/api/bases/${EDIT.base.nome}/regras/${encodeURIComponent(id)}`, "DELETE"));
});

$("#nr-add").addEventListener("click", tentar(async () => {
  const d = await api(`/api/bases/${EDIT.base.nome}/regras`, "POST",
    { texto: $("#nr-texto").value, prioridade: Number($("#nr-prio").value || 0), descricao: $("#nr-desc").value });
  $("#nr-texto").value = ""; $("#nr-desc").value = ""; $("#nr-prio").value = 0;
  mostrarEditor(d); toast("Regra adicionada");
}));
$("#nf-add").addEventListener("click", tentar(async () => {
  const a = $("#nf-attr").value.trim(), v = $("#nf-valor").value.trim();
  if (!a || !v) throw new Error("Informe atributo e valor");
  mostrarEditor(await api(`/api/bases/${EDIT.base.nome}/fatos/${encodeURIComponent(a)}`, "PUT", { valor: v }));
  $("#nf-attr").value = ""; $("#nf-valor").value = "";
}));
$("#ed-salvar-info").addEventListener("click", tentar(async () => {
  mostrarEditor(await api(`/api/bases/${EDIT.base.nome}/info`, "PUT", {
    descricao: $("#ed-desc").value, objetivos: $("#ed-obj").value.split(",") }));
  toast("Salvo");
}));
$("#ed-nova").addEventListener("click", tentar(async () => {
  const nome = prompt("Nome da nova base (letras, números, _ e -):");
  if (!nome) return;
  const d = await api("/api/bases", "POST", { nome });
  await carregarListaEditor(); $("#ed-base").value = nome; mostrarEditor(d);
}));
$("#ed-excluir").addEventListener("click", tentar(async () => {
  if (!EDIT || !confirm(`Excluir a base «${EDIT.base.nome}» definitivamente?`)) return;
  await api("/api/bases/" + EDIT.base.nome, "DELETE");
  toast("Base excluída"); await carregarListaEditor();
}));
$("#ed-exportar").addEventListener("click", () => {
  if (!EDIT) return;
  const blob = new Blob([JSON.stringify(EDIT.base, null, 2)], { type: "application/json" });
  const a = el("a", { href: URL.createObjectURL(blob), download: EDIT.base.nome + ".json" });
  document.body.append(a); a.click(); a.remove();
});
$("#ed-importar").addEventListener("click", () => $("#ed-arquivo").click());
$("#ed-arquivo").addEventListener("change", tentar(async (e) => {
  const f = e.target.files[0]; if (!f) return;
  const dados = JSON.parse(await f.text());
  const nome = (dados.nome || f.name.replace(/\.json$/i, "")).replace(/[^A-Za-z0-9_\-]/g, "_");
  await api("/api/bases", "POST", { nome, base: dados });
  e.target.value = "";
  await carregarListaEditor(); $("#ed-base").value = nome; await abrirBase(nome); toast("Base importada");
}));

carregarBases();
