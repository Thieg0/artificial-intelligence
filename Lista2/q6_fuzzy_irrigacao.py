import numpy as np, skfuzzy as fuzz
from skfuzzy import control as ctrl
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt

umid = ctrl.Antecedent(np.arange(0,101,1),'umidade')      # % do solo
temp = ctrl.Antecedent(np.arange(0,46,1),'temperatura')   # graus C
tempo = ctrl.Consequent(np.arange(0,61,1),'irrigacao')    # minutos
umid['seca']=fuzz.trapmf(umid.universe,[0,0,20,40])
umid['media']=fuzz.trimf(umid.universe,[30,50,70])
umid['umida']=fuzz.trapmf(umid.universe,[60,80,100,100])
temp['fria']=fuzz.trapmf(temp.universe,[0,0,10,20])
temp['amena']=fuzz.trimf(temp.universe,[15,25,35])
temp['quente']=fuzz.trapmf(temp.universe,[30,38,45,45])
tempo['nenhuma']=fuzz.trimf(tempo.universe,[0,0,10])
tempo['curta']=fuzz.trimf(tempo.universe,[5,15,30])
tempo['media']=fuzz.trimf(tempo.universe,[20,35,50])
tempo['longa']=fuzz.trapmf(tempo.universe,[40,50,60,60])
R=[ctrl.Rule(umid['seca'] & temp['quente'],tempo['longa']),
   ctrl.Rule(umid['seca'] & temp['amena'],tempo['media']),
   ctrl.Rule(umid['seca'] & temp['fria'],tempo['curta']),
   ctrl.Rule(umid['media'] & temp['quente'],tempo['media']),
   ctrl.Rule(umid['media'] & temp['amena'],tempo['curta']),
   ctrl.Rule(umid['media'] & temp['fria'],tempo['nenhuma']),
   ctrl.Rule(umid['umida'],tempo['nenhuma'])]
sim=ctrl.ControlSystemSimulation(ctrl.ControlSystem(R))
def run(u,t):
    sim.input['umidade']=u; sim.input['temperatura']=t; sim.compute(); return sim.output['irrigacao']
if __name__=='__main__':
    print('defuzzificacao: centroide (padrao do skfuzzy)')
    for u,t in [(15,40),(35,28),(50,25),(55,12),(85,30),(45,36)]:
        print(u,t,round(run(u,t),2))
    # detalhe do caso (35, 28): graus de pertinencia e ativacao das regras
    u,t=35,28
    mu={k:float(fuzz.interp_membership(umid.universe,umid[k].mf,u)) for k in ('seca','media','umida')}
    mt={k:float(fuzz.interp_membership(temp.universe,temp[k].mf,t)) for k in ('fria','amena','quente')}
    print('pertinencias umidade',mu,'temperatura',mt)
    regs=[('seca','quente','longa'),('seca','amena','media'),('seca','fria','curta'),('media','quente','media'),('media','amena','curta'),('media','fria','nenhuma'),('umida',None,'nenhuma')]
    for a,b,c in regs:
        w=mu[a] if b is None else min(mu[a],mt[b]); print(a,b,c,round(w,3))
    # agregacao manual e centroide para conferir
    x=tempo.universe; agg=np.zeros_like(x,dtype=float)
    for a,b,c in regs:
        w=mu[a] if b is None else min(mu[a],mt[b])
        agg=np.maximum(agg,np.minimum(w,tempo[c].mf))
    print('centroide manual',round(fuzz.defuzz(x,agg,'centroid'),2),'bisector',round(fuzz.defuzz(x,agg,'bisector'),2),'mom',round(fuzz.defuzz(x,agg,'mom'),2))
    fig,ax=plt.subplots(1,4,figsize=(18,3.4))
    for a,v,tt in ((ax[0],umid,'Umidade do solo (%)'),(ax[1],temp,'Temperatura (°C)'),(ax[2],tempo,'Irrigação (min)')):
        for k,term in v.terms.items(): a.plot(v.universe,term.mf,label=k)
        a.set_title(tt); a.legend(fontsize=7)
    ax[3].fill_between(x,agg,alpha=.4); ax[3].axvline(fuzz.defuzz(x,agg,'centroid'),color='r'); ax[3].set_title('Agregação (35%, 28°C) e centroide')
    plt.tight_layout(); plt.savefig('q6_fuzzy.png',dpi=110)
    # superficie
    U,T=np.meshgrid(range(0,101,10),range(0,46,5)); Z=np.vectorize(run)(U,T)
    print(np.round(Z[::2,::2],1))
