"""Verifica em Python os resultados esperados das consultas Cypher da Questao 14 (grafo de disciplinas)."""
import networkx as nx
pre={'Algoritmos':[], 'Calculo1':[], 'EstruturasDados':['Algoritmos'], 'Probabilidade':['Calculo1'],
     'IA':['EstruturasDados','Probabilidade'], 'AprendizadoMaquina':['IA']}
cursou={'Ana':['Algoritmos','EstruturasDados','Calculo1','Probabilidade'],'Bruno':['Algoritmos','Calculo1'],
        'Carla':['Algoritmos','EstruturasDados','Calculo1','Probabilidade','IA']}
G=nx.DiGraph(); [G.add_edge(d,p) for d,ps in pre.items() for p in ps]     # d -> p : TEM_PRE_REQUISITO
print('1) pre-requisitos transitivos de AprendizadoMaquina:',sorted(nx.descendants(G,'AprendizadoMaquina')))
for a,c in cursou.items():
    pode=[d for d,ps in pre.items() if d not in c and all(p in c for p in ps)]
    print('2) pode cursar',a,':',sorted(pode))
# 3) recomendacao colaborativa: disciplinas cursadas por alunos que cursaram o que Bruno cursou, e que Bruno nao cursou, ordenadas por frequencia
b=set(cursou['Bruno']); cont={}
for a,c in cursou.items():
    if a!='Bruno' and b & set(c):
        for d in c:
            if d not in b: cont[d]=cont.get(d,0)+1
print('3) candidatas para Bruno por co-ocorrencia:',sorted(cont.items(),key=lambda t:(-t[1],t[0])))
# 3b) filtrando as que ele ja pode cursar
print('3b) filtradas por pre-requisito:',[d for d,_ in sorted(cont.items(),key=lambda t:(-t[1],t[0])) if all(p in b for p in pre[d])])
