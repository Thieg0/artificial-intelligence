"""Sistema de apoio ao diagnostico medico por Raciocinio Baseado em Casos (RBC). Casos ficticios, fins educacionais."""
import json, os, sys
SINTOMAS = ['febre','tosse','dor_garganta','coriza','dor_muscular','dor_cabeca','nausea','vomito','diarreia','dor_abdominal',
            'falta_ar','manchas_pele','fadiga','sede_excessiva','urina_frequente','visao_embacada','sensibilidade_luz']
TRAT = {'Gripe':'Repouso, hidratacao e antitermico; antiviral se indicado pelo medico.',
        'COVID-19':'Isolamento, hidratacao, monitorar saturacao; procurar atendimento se houver falta de ar.',
        'Gastroenterite':'Hidratacao oral (soro), dieta leve; avaliar se vomitos persistirem.',
        'Dengue':'Hidratacao intensa, evitar AINEs, acompanhamento por sinais de alarme.',
        'Diabetes tipo 2':'Avaliacao laboratorial (glicemia), orientacao alimentar e acompanhamento medico.',
        'Enxaqueca':'Ambiente escuro e silencioso, analgesico; acompanhamento neurologico se recorrente.'}
def caso(id_,d,*s): return dict(id=id_,sintomas={x:1 for x in s},diagnostico=d,tratamento=TRAT[d])
BASE0=[caso(1,'Gripe','febre','tosse','dor_garganta','coriza','dor_muscular','fadiga'),
 caso(2,'Gripe','febre','tosse','coriza','dor_muscular','dor_cabeca'),
 caso(3,'Gripe','febre','dor_garganta','coriza','fadiga'),
 caso(4,'COVID-19','febre','tosse','falta_ar','fadiga','dor_muscular'),
 caso(5,'COVID-19','febre','tosse','dor_cabeca','fadiga','falta_ar'),
 caso(6,'COVID-19','tosse','dor_garganta','febre','dor_cabeca'),
 caso(7,'Gastroenterite','nausea','vomito','diarreia','dor_abdominal'),
 caso(8,'Gastroenterite','nausea','diarreia','dor_abdominal','febre'),
 caso(9,'Gastroenterite','vomito','diarreia','fadiga'),
 caso(10,'Dengue','febre','dor_cabeca','dor_muscular','manchas_pele','nausea'),
 caso(11,'Dengue','febre','dor_muscular','manchas_pele','fadiga','dor_cabeca'),
 caso(12,'Dengue','febre','manchas_pele','nausea','vomito','dor_muscular'),
 caso(13,'Diabetes tipo 2','sede_excessiva','urina_frequente','visao_embacada','fadiga'),
 caso(14,'Diabetes tipo 2','sede_excessiva','urina_frequente','fadiga'),
 caso(15,'Diabetes tipo 2','urina_frequente','visao_embacada','sede_excessiva','dor_cabeca'),
 caso(16,'Enxaqueca','dor_cabeca','sensibilidade_luz','nausea'),
 caso(17,'Enxaqueca','dor_cabeca','sensibilidade_luz','vomito','visao_embacada')]
ARQ='base_casos.json'
def carregar():
    if os.path.exists(ARQ): return json.load(open(ARQ))
    return [dict(c) for c in BASE0]
def salvar(b): json.dump(b,open(ARQ,'w'),ensure_ascii=False,indent=1)
def sim(q,c):
    """Similaridade de Jaccard sobre conjuntos de sintomas presentes: |A∩B| / |A∪B|."""
    a=set(q); b=set(c['sintomas']); return len(a&b)/len(a|b) if a|b else 0
def retrieve(q,base,k=3):
    return sorted(((sim(q,c),c) for c in base),key=lambda t:(-t[0],t[1]['id']))[:k]
def reuse(viz):
    """Voto ponderado pela similaridade entre os k casos recuperados."""
    v={}
    for s,c in viz: v[c['diagnostico']]=v.get(c['diagnostico'],0)+s
    tot=sum(v.values()) or 1
    rank=sorted(v.items(),key=lambda t:-t[1]); return rank[0][0],{d:round(x/tot,3) for d,x in rank}
def revise(sugerido,confirmado=None):
    return confirmado or sugerido
def retain(base,q,diag):
    base.append(dict(id=max(c['id'] for c in base)+1,sintomas={s:1 for s in q},diagnostico=diag,tratamento=TRAT.get(diag,'A definir pelo medico.')))
    return base
def consultar(q,base,k=3,verbose=True):
    viz=retrieve(q,base,k); diag,conf=reuse(viz)
    if verbose:
        print('Sintomas:',sorted(q))
        for s,c in viz: print(f"  caso {c['id']:>2} {c['diagnostico']:<15} sim={s:.3f}")
        print('  Sugestao:',diag,conf,'|',TRAT.get(diag))
    return diag,conf,viz
if __name__=='__main__':
    base=carregar()
    if len(sys.argv)>1:   # uso interativo: python q7_rbc_diagnostico.py febre tosse ...
        q=sys.argv[1:]; diag,conf,_=consultar(q,base)
        r=input('Confirmar diagnostico? (Enter = aceitar, ou digite o correto): ').strip()
        d=revise(diag,r or None); base=retain(base,q,d); salvar(base); print('Caso retido como',d)
