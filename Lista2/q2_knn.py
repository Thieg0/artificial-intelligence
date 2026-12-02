import pandas as pd
from collections import Counter
df = pd.read_csv('q1_base_ampliada.csv')
A = [c for c in df.columns if c not in ('Exemplo','Risco')]
def dist(x,y): return sum(x[a]!=y[a] for a in A)   # Hamming (overlap) em atributos categoricos
def knn(q, base, k, peso=False):
    d = sorted(((dist(q,r),r['Exemplo'],r['Risco']) for _,r in base.iterrows()), key=lambda t:(t[0],int(t[1][1:])))
    viz = d[:k]; v = Counter()
    for dd,e,c in viz: v[c]+= (1/(1+dd) if peso else 1)
    return v.most_common(1)[0][0], viz, v
# consulta nova
q = dict(Historia_Credito='Boa',Divida='Baixa',Garantia='Adequada',Renda='$15 a $35k',Tempo_Emprego='Longo',Faixa_Etaria='Jovem')
print('Consulta:',q)
d=sorted(((dist(q,r),r['Exemplo'],r['Risco']) for _,r in df.iterrows()),key=lambda t:(t[0],int(t[1][1:])))
for t in d[:10]: print(t)
print('distribuicao de distancias',Counter(t[0] for t in d))
for k in (1,3,5,7):
    c,viz,v=knn(q,df,k); print('k',k,c,dict(v),[(e,dd) for dd,e,_ in viz])
# leave-one-out
print('LOO')
for k in (1,3,5,7,9):
    for w in (False,True):
        ok=0
        for i in range(len(df)):
            base=df.drop(i); c,_,_=knn(df.iloc[i],base,k,w); ok+= c==df.iloc[i]['Risco']
        print(f'k={k} peso={w} acc={ok}/30={ok/30:.3f}')
# matriz de confusao k=3 simples
from collections import defaultdict
M=defaultdict(int)
for i in range(30):
    c,_,_=knn(df.iloc[i],df.drop(i),3); M[(df.iloc[i]['Risco'],c)]+=1
print(dict(M))
