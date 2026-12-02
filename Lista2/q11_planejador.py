"""Agente classico (busca/otimizacao sobre o espaco de planos) para o problema do professor. Janela 14h-18h, reuniao fixa 16h-17h."""
import itertools
T={'A':dict(nome='Preparar aula de IA',dur=90,prio='Alta',prazo='hoje'),
   'B':dict(nome='Corrigir trabalhos',dur=120,prio='Media',prazo='amanha'),
   'C':dict(nome='Reuniao de pesquisa',dur=60,prio='Alta',prazo='hoje',fixa=(16*60,17*60)),
   'D':dict(nome='Revisar artigo',dur=60,prio='Baixa',prazo='semana')}
PESO={'Alta':10,'Media':5,'Baixa':2}
INI,FIM=14*60,18*60
def util(feitas):
    u=sum(PESO[T[k]['prio']] for k in feitas)
    pen=sum(PESO[T[k]['prio']] for k in T if T[k]['prazo']=='hoje' and k not in feitas)*2   # perder prazo de hoje custa o dobro do valor
    return u-pen
def fmt(m): return f'{m//60:02d}:{m%60:02d}'
melhor=[]
for r in range(len(T)+1):
    for sub in itertools.combinations(T,r):
        if 'C' not in sub: continue
        livres=[(INI,16*60),(17*60,FIM)]; mov=[k for k in sub if k!='C']
        for ordem in itertools.permutations(mov):
            lv=[list(x) for x in livres]; plano=[('C',16*60,17*60)]; ok=True
            for k in ordem:
                for s in lv:
                    if s[1]-s[0]>=T[k]['dur']: plano.append((k,s[0],s[0]+T[k]['dur'])); s[0]+=T[k]['dur']; break
                else: ok=False; break
            if ok: melhor.append((util(sub),sorted(plano,key=lambda p:p[1]),sub))
melhor.sort(key=lambda x:-x[0])
vistos=set()
print('Planos viaveis (sem dividir tarefas), por utilidade:')
for u,pl,sub in melhor:
    k=tuple(sorted(sub))
    if k in vistos: continue
    vistos.add(k); print(u,[f'{a} {fmt(b)}-{fmt(c)}' for a,b,c in pl])
print('Tempo total de A+B+C =',90+120+60,'min; janela =',FIM-INI,'min')
# com divisao permitida de B
print('Com divisao: A 14:00-15:30, B 15:30-16:00 (30) + 17:00-18:00 (60) = 90 de 120 min; B restante 30 min amanha')
