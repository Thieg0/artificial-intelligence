from pgmpy.models import DiscreteBayesianNetwork
from pgmpy.factors.discrete import TabularCPD
from pgmpy.inference import VariableElimination
S=['nao','sim']
m=DiscreteBayesianNetwork([('Vacinado','Gripe'),('Contato','Gripe'),('Gripe','Febre'),('Gripe','Tosse'),('Alergia','Tosse'),('Gripe','DorMuscular')])
def cpd(v,p1,ev=None,evc=None,table=None):
    if ev is None: return TabularCPD(v,2,[[1-p1],[p1]],state_names={v:S})
    return TabularCPD(v,2,[[1-x for x in table],list(table)],evidence=ev,evidence_card=[2]*len(ev),state_names={v:S,**{e:S for e in ev}})
m.add_cpds(cpd('Vacinado',0.50), cpd('Contato',0.20), cpd('Alergia',0.20),
  # colunas: (Vac,Cont) = (nao,nao),(nao,sim),(sim,nao),(sim,sim)
  cpd('Gripe',None,['Vacinado','Contato'],table=[0.05,0.40,0.02,0.15]),
  cpd('Febre',None,['Gripe'],table=[0.05,0.85]),
  # (Gripe,Alergia) = (nao,nao),(nao,sim),(sim,nao),(sim,sim)
  cpd('Tosse',None,['Gripe','Alergia'],table=[0.10,0.50,0.85,0.95]),
  cpd('DorMuscular',None,['Gripe'],table=[0.10,0.70]))
assert m.check_model()
inf=VariableElimination(m)
def P(ev=None,var='Gripe'):
    return inf.query([var],evidence=ev or {},show_progress=False).values[1]
if __name__=='__main__':
    print('Estrutura:',sorted(m.edges())); print('Independencias locais:'); print(m.get_independencies())
    print('prior Gripe',round(P(),4),'Febre',round(P(var='Febre'),4),'Tosse',round(P(var='Tosse'),4))
    print('--- Exp 1: evidencias sequenciais')
    ev={}
    print('0 prior',round(P(),4))
    for k,v in [('Febre','sim'),('Tosse','sim'),('DorMuscular','sim'),('Vacinado','sim'),('Contato','sim')]:
        ev[k]=v; print('+',k,v,round(P(ev),4))
    print('--- Exp 2: Tosse isolada x Febre isolada x Dor isolada')
    for e in [{'Febre':'sim'},{'Tosse':'sim'},{'DorMuscular':'sim'},{'Febre':'nao'},{'Tosse':'sim','Alergia':'sim'},{'Tosse':'sim','Alergia':'nao'}]:
        print(e,round(P(e),4))
    print('--- Exp 3: comparar conjuntos')
    for e in [{'Febre':'sim','Tosse':'sim','DorMuscular':'sim'},{'Febre':'sim','Tosse':'sim','DorMuscular':'sim','Vacinado':'sim'},
              {'Febre':'nao','Tosse':'sim','DorMuscular':'nao','Alergia':'sim'},{'Febre':'sim','Tosse':'nao'},
              {'Febre':'sim','Tosse':'sim','DorMuscular':'sim','Contato':'sim','Vacinado':'nao'}]:
        print(e,round(P(e),4))
    # P(Alergia | Tosse) explaining away
    print('P(Alergia|Tosse)',round(P({'Tosse':'sim'},'Alergia'),4),'P(Alergia|Tosse,Gripe=sim)',round(P({'Tosse':'sim','Gripe':'sim'},'Alergia'),4),'prior',0.2)
    # sensibilidade de cada evidencia individual: razao de verossimilhanca
    for n,(a,b) in {'Febre':(0.85,0.05),'DorMuscular':(0.70,0.10)}.items(): print('LR',n,a/b)
