"""Q12: Assistente de planejamento academico — agente LLM com ferramentas, verificador e explicabilidade.
Fluxo: texto livre -> [LLM interpreta em JSON] -> [ferramenta: planejador exato] -> [verificador de restricoes] -> [explicacao com rastro].
Com MIMO_API_KEY, GEMINI_API_KEY ou ANTHROPIC_API_KEY usa um LLM; sem chave, usa um interpretador por regras (modo offline)."""
import os, re, json, itertools
PESO={'alta':10,'media':5,'baixa':2}
def fmt(m): return f'{m//60:02d}:{m%60:02d}'
# ---------- 1. Interpretacao (LLM ou fallback) ----------
PERFIL=("Perfil do usuario (use estes padroes quando o pedido nao disser o contrario): "
        "o expediente comeca as 14:00; 'N horas disponiveis' => janela=[840, 840+N*60] (minutos desde 00:00). "
        "Tarefas conhecidas, com id fixo: A='Preparar aula' (90 min, alta, prazo hoje); "
        "B='Corrigir trabalhos' (120 min, media, prazo amanha); "
        "C='Reuniao de pesquisa' (60 min, alta, prazo hoje, fixa=[960,1020], ou seja 16:00-17:00); "
        "D='Revisar artigo' (60 min, baixa, prazo semana). "
        "Se o pedido citar outra duracao, prioridade ou prazo, o pedido prevalece sobre o perfil.")
PROMPT=("Converta o pedido em JSON {janela:[inicio_min,fim_min], tarefas:[{id,nome,dur_min,prioridade(alta|media|baixa),"
        "prazo(hoje|amanha|semana),fixa:[ini_min,fim_min]|null}]}. Inclua so as tarefas pedidas. "+PERFIL+" Responda somente o JSON.")
def _extrair_json(txt):
    """Modelos com raciocinio podem devolver cercas de codigo ou texto extra: pega o primeiro objeto JSON."""
    txt=re.sub(r"```(?:json)?","",txt)
    i,f=txt.find("{"),txt.rfind("}")
    return json.loads(txt[i:f+1])
def interpretar_llm(texto):
    """Provedor escolhido pela variavel de ambiente que estiver definida (ordem: MIMO, GEMINI, ANTHROPIC)."""
    msg=PROMPT+"\n\nPedido: "+texto
    if os.environ.get("MIMO_API_KEY"):          # Xiaomi MiMo (API compativel com OpenAI)
        from openai import OpenAI
        c=OpenAI(api_key=os.environ["MIMO_API_KEY"],base_url=os.environ.get("MIMO_BASE_URL","https://api.xiaomimimo.com/v1"))
        r=c.chat.completions.create(model=os.environ.get("MODELO","mimo-v2.6-pro"),messages=[{"role":"user","content":msg}],temperature=0)
        return _extrair_json(r.choices[0].message.content),"llm:mimo"
    if os.environ.get("GEMINI_API_KEY"):        # Google Gemini (endpoint compativel com OpenAI)
        from openai import OpenAI
        c=OpenAI(api_key=os.environ["GEMINI_API_KEY"],base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
        r=c.chat.completions.create(model=os.environ.get("MODELO","gemini-3.5-flash-lite"),messages=[{"role":"user","content":msg}],temperature=0)
        return _extrair_json(r.choices[0].message.content),"llm:gemini"
    import anthropic                            # Claude (exige ANTHROPIC_API_KEY)
    r=anthropic.Anthropic().messages.create(model=os.environ.get("MODELO","claude-sonnet-4-5"),max_tokens=800,
        messages=[{"role":"user","content":msg}])
    return _extrair_json(r.content[0].text),"llm:claude"
def interpretar_regras(texto):
    t=texto.lower(); tar=[]
    cat=[('aula',  'Preparar aula',90,'alta','hoje'),('corrig','Corrigir trabalhos',120,'media','amanha'),
         ('reuni', 'Reuniao de pesquisa',60,'alta','hoje'),('artigo','Revisar artigo',60,'baixa','semana')]
    for i,(kw,nome,dur,pr,pz) in enumerate(cat):
        if kw in t:
            fixa=[16*60,17*60] if kw=='reuni' else None
            tar.append(dict(id='ABCD'[i],nome=nome,dur_min=dur,prioridade=pr,prazo=pz,fixa=fixa))
    h=re.search(r'(\w+) horas',t); mapa={'quatro':4,'tres':3,'três':3,'duas':2,'cinco':5}
    horas=mapa.get(h.group(1),4) if h else 4
    return dict(janela=[14*60,14*60+horas*60],tarefas=tar)
def interpretar(texto):
    if any(os.environ.get(k) for k in ('MIMO_API_KEY','GEMINI_API_KEY','ANTHROPIC_API_KEY')):
        try: return interpretar_llm(texto)
        except Exception as e: print('[aviso] LLM indisponivel, usando regras:',e)
    return interpretar_regras(texto),'regras'
# ---------- 2. Ferramenta: planejador exato (busca em espaco de planos) ----------
def utilidade(tarefas,feitas):
    u=sum(PESO[t['prioridade']] for t in tarefas if t['id'] in feitas)
    pen=2*sum(PESO[t['prioridade']] for t in tarefas if t['prazo']=='hoje' and t['id'] not in feitas)
    return u-pen
def planejar(spec):
    ini,fim=spec['janela']; tarefas=spec['tarefas']; fixas=[t for t in tarefas if t.get('fixa')]; mov=[t for t in tarefas if not t.get('fixa')]
    livres=[[ini,fim]]
    for f in sorted(fixas,key=lambda t:t['fixa'][0]):
        a,b=f['fixa']; novos=[]
        for s,e in livres:
            if b<=s or a>=e: novos.append([s,e])
            else:
                if s<a: novos.append([s,a])
                if b<e: novos.append([b,e])
        livres=novos
    melhor=None
    for r in range(len(mov)+1):
        for sub in itertools.combinations(mov,r):
            for ordem in itertools.permutations(sub):
                lv=[x[:] for x in livres]; plano=[(f['id'],f['fixa'][0],f['fixa'][1]) for f in fixas]; ok=True
                for t in ordem:
                    for s in lv:
                        if s[1]-s[0]>=t['dur_min']: plano.append((t['id'],s[0],s[0]+t['dur_min'])); s[0]+=t['dur_min']; break
                    else: ok=False; break
                if ok:
                    u=utilidade(tarefas,{p[0] for p in plano})
                    if melhor is None or u>melhor[0]: melhor=(u,sorted(plano,key=lambda p:p[1]))
    return melhor
# ---------- 3. Verificador independente ----------
def verificar(spec,plano):
    erros=[]; ini,fim=spec['janela']; T={t['id']:t for t in spec['tarefas']}
    for i,(k,a,b) in enumerate(plano):
        if a<ini or b>fim: erros.append(f'{k} fora da janela')
        if b-a!=T[k]['dur_min']: erros.append(f'{k} com duracao errada')
        if T[k].get('fixa') and [a,b]!=T[k]['fixa']: erros.append(f'{k} nao respeita horario fixo')
        for k2,a2,b2 in plano[i+1:]:
            if a<b2 and a2<b: erros.append(f'{k} e {k2} se sobrepoem')
    for t in spec['tarefas']:
        if t['prazo']=='hoje' and t['id'] not in {p[0] for p in plano}: erros.append(f"{t['id']} urgente nao agendada")
    return erros
# ---------- 4. Explicacao com rastro ----------
def explicar(spec,res):
    u,plano=res; T={t['id']:t for t in spec['tarefas']}; feitas={p[0] for p in plano}; L=[]
    for k,a,b in plano:
        t=T[k]; motivo='horario fixo' if t.get('fixa') else f"prioridade {t['prioridade']}, prazo {t['prazo']}"
        L.append(f"{fmt(a)}-{fmt(b)} {t['nome']}: {motivo}.")
    for t in spec['tarefas']:
        if t['id'] in feitas: continue
        L.append(f"NAO AGENDADA: {t['nome']} ({t['dur_min']} min, {t['prioridade']}, prazo {t['prazo']}): ")
        L[-1]+=("nao cabe nos intervalos livres sem comprometer tarefas de maior valor ou sem dividir; o prazo permite fazer depois." if t['prazo']!='hoje' else "nao havia como encaixar.")
    L.append(f'Utilidade total do plano: {u}. Alternativas foram comparadas por busca exaustiva e este plano maximiza a utilidade.')
    return L
def atender(texto):
    spec,modo=interpretar(texto); print(f'[interpretacao: {modo}]',json.dumps(spec,ensure_ascii=False))
    res=planejar(spec); erros=verificar(spec,res[1]); print('[verificador]','ok' if not erros else erros)
    for l in explicar(spec,res): print('  ',l)
if __name__=='__main__':
    atender("Preciso preparar uma aula de Inteligência Artificial, corrigir trabalhos de alunos e participar de uma reunião de pesquisa. Tenho apenas quatro horas disponíveis hoje. A preparação da aula é urgente, mas a correção dos trabalhos precisa ser concluída até amanhã. Organize minhas atividades da melhor maneira possível.")
    print('--- pedido 2 (inclui revisar artigo)')
    atender("Preciso preparar a aula, corrigir os trabalhos, ir à reunião de pesquisa e revisar um artigo; tenho quatro horas hoje.")
