from q7_rbc_diagnostico import *
import copy
base=copy.deepcopy(BASE0)
print('Casos:',len(base),'Doencas:',sorted({c['diagnostico'] for c in base}))
consultas=[(['febre','tosse','coriza','dor_garganta'],None),
 (['febre','manchas_pele','dor_muscular','nausea'],None),
 (['sede_excessiva','urina_frequente','fadiga'],None),
 (['dor_cabeca','sensibilidade_luz'],None),
 (['febre','tosse','falta_ar','dor_cabeca'],'COVID-19')]
for q,corr in consultas:
    d,conf,_=consultar(q,base)
print('--- Revise + Retain')
q=['febre','tosse','dor_cabeca','dor_garganta','coriza']
d,conf,_=consultar(q,base)
d=revise(d,'Gripe'); base=retain(base,q,d); print('retido; base com',len(base),'casos')
d2,conf2,_=consultar(['febre','tosse','coriza','dor_cabeca','dor_garganta'],base)
# validacao leave-one-out
ok=0
for i,c in enumerate(BASE0):
    b=[x for j,x in enumerate(BASE0) if j!=i]; d,_,_=consultar(list(c['sintomas']),b,verbose=False); ok+= d==c['diagnostico']
print(f'LOO: {ok}/{len(BASE0)} = {ok/len(BASE0):.3f}')
