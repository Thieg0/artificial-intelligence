"""Mini-ELIZA (estilo Weizenbaum 1966): palavras-chave com precedencia, decomposicao, remontagem ciclica, reflexao de pronomes, memoria."""
import re, itertools
REFLECT={'i':'you','me':'you','my':'your','am':'are',"i'm":'you are','you':'I','your':'my','myself':'yourself','mine':'yours',"i've":'you have'}
RULES=[ # (palavra-chave, precedencia, [(padrao de decomposicao, [remontagens])])
 ('sorry',0,[(r'.*',['Please do not apologize.','Apologies are not necessary.'])]),
 ('remember',5,[(r'.*i remember (.*)',['Do you often think of {0}?','What else do you recall?']),(r'.*',['What do you remember?'])]),
 ('computer',50,[(r'.*',['Do computers worry you?','Why do you mention computers?'])]),
 ('mother',10,[(r'.*',['Tell me more about your family.','Who else in your family comes to mind?'])]),
 ('father',10,[(r'.*',['Tell me more about your family.','Who else in your family comes to mind?'])]),
 ('i am',0,[(r'.*i am (.*)',['How long have you been {0}?','Do you believe it is normal to be {0}?']),(r'.*i\'m (.*)',['How long have you been {0}?'])]),
 ('i feel',0,[(r'.*i feel (.*)',['Do you often feel {0}?','Why do you feel {0}?'])]),
 ('because',0,[(r'.*',['Is that the real reason?','What other reasons come to mind?'])]),
 ('my',2,[(r'.*my (.*)',['Your {0}?','Why do you say your {0}?','Does that suggest anything else which belongs to you?'])]),
 ('you',0,[(r'.*you are (.*)',['What makes you think I am {0}?']),(r'.*',['We were discussing you, not me.'])]),
 ('always',1,[(r'.*',['Can you think of a specific example?'])]),
 ('i want',0,[(r'.*i want (.*)',['What would it mean to you if you got {0}?','Why do you want {0}?'])]),
]
NOKEY=['Please go on.','I see.','Tell me more.']
class Eliza:
    def __init__(s): s.cic={}; s.mem=[]; s.nk=itertools.cycle(NOKEY)
    def reflect(s,t): return ' '.join(REFLECT.get(w,w) for w in t.split())
    def next(s,k,opts): s.cic[k]=s.cic.get(k,-1)+1; return opts[s.cic[k]%len(opts)]
    def reply(s,text):
        t=re.sub(r'[^\w\s\']','',text.lower()).strip(); trace=[]
        if not t: return 'Please say something.',trace
        achadas=[(p,k,d) for k,p,d in RULES if re.search(r'\b'+re.escape(k)+r'\b',t)]
        if not achadas:
            if s.mem: r=s.mem.pop(0); return r,['sem palavra-chave -> recupera MEMORIA']
            return next(s.nk),['sem palavra-chave -> resposta generica']
        p,k,d=max(achadas,key=lambda x:x[0]); trace.append(f"palavra-chave='{k}' precedencia={p}")
        for pat,remont in d:
            m=re.match(pat,t)
            if m:
                g=[s.reflect(x) for x in m.groups()]; trace.append(f'decomposicao /{pat}/ fragmento={g}')
                r=s.next((k,pat),remont).format(*g); trace.append('remontagem -> '+r)
                if k=='my' and g: s.mem.append(f'Earlier you said your {g[0]}. Does that bear on this?')
                return r,trace
        return next(s.nk),trace
if __name__=='__main__':
    e=Eliza()
    for u in ["Men are all alike.","I am unhappy because my mother ignores me.","I feel that my computer is always against me.",
              "I want to get a good grade.","You are like my father in some ways.","Because I am tired.","Sorry, bananas fly at night.","The weather is cloudy."]:
        r,tr=e.reply(u); print('U:',u); print('E:',r); [print('    ·',x) for x in tr]
