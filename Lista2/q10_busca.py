import heapq
from collections import deque
E = {('A','B'):4,('A','D'):3,('B','C'):5,('B','E'):2,('C','F'):2,('D','E'):4,
     ('D','G'):6,('E','F'):3,('E','H'):5,('F','I'):4,('G','H'):3,('H','I'):2}
G = {}
for (u,v),c in E.items():
    G.setdefault(u,{})[v]=c; G.setdefault(v,{})[u]=c
H = dict(A=10,B=8,C=6,D=9,E=6,F=4,G=5,H=2,I=0)
def cost(p): return sum(G[a][b] for a,b in zip(p,p[1:]))

def dfs(s,g):
    fr=[(s,[s])]; vis=set(); order=[]
    while fr:
        n,p=fr.pop()
        if n in vis: continue
        vis.add(n); order.append(n)
        if n==g: return order,p
        for m in sorted(G[n],reverse=True):
            if m not in vis: fr.append((m,p+[m]))
def bfs(s,g):
    fr=deque([(s,[s])]); vis={s}; order=[]
    while fr:
        n,p=fr.popleft(); order.append(n)
        if n==g: return order,p
        for m in sorted(G[n]):
            if m not in vis: vis.add(m); fr.append((m,p+[m]))
def best(s,g,h=None,verbose=False):
    h = h or (lambda n:0)
    fr=[(h(s),0,s,[s])]; closed={}; order=[]; log=[]
    while fr:
        f,gc,n,p=heapq.heappop(fr)
        if n in closed and closed[n]<=gc: continue
        closed[n]=gc; order.append(n); log.append((n,gc,h(n),f))
        if n==g: return order,p,log
        for m,c in sorted(G[n].items()):
            if m not in closed or closed[m]>gc+c:
                heapq.heappush(fr,(gc+c+h(m),gc+c,m,p+[m]))
for name,fn in (('DFS',dfs),('BFS',bfs)):
    o,p=fn('A','I'); print(name,'ordem',o,'rota','-'.join(p),'custo',cost(p),'expandidos',len(o))
o,p,l=best('A','I'); print('UCS ordem',o,'rota','-'.join(p),'custo',cost(p),'expandidos',len(o))
for x in l: print('  ',x)
o,p,l=best('A','I',lambda n:H[n]); print('A* ordem',o,'rota','-'.join(p),'custo',cost(p),'expandidos',len(o))
for n,g,h,f in l: print(f'   {n}: g={g} h={h} f={f}')
# admissibilidade / consistencia
_,_,lx=best('A','I')
true={n:None for n in G}
import itertools
for n in G:
    r=best(n,'I'); true[n]=cost(r[1])
print('h*',true,'admissivel',all(H[n]<=true[n] for n in G))
print('consistente',all(H[u]<=c+H[v] for u in G for v,c in G[u].items()))
# parte 5: visitar D e F
def tr(state):
    n,d,f=state
    for m,c in G[n].items():
        yield (m,d or m=='D',f or m=='F'),c
def search(h):
    s=('A',False,False); fr=[(h(s),0,s,[s[0]])]; closed={}; order=[]; log=[]
    while fr:
        f,g,st,p=heapq.heappop(fr)
        if st in closed and closed[st]<=g: continue
        closed[st]=g; order.append(st); log.append((st,g,h(st),f))
        if st[0]=='I' and st[1] and st[2]: return order,p,g,log
        for ns,c in tr(st):
            if ns not in closed or closed[ns]>g+c: heapq.heappush(fr,(g+c+h(ns),g+c,ns,p+[ns[0]]))
o,p,g,l=search(lambda s:0); print('UCS estendido rota','-'.join(p),'custo',g,'expandidos',len(o))
o,p,g,l=search(lambda s:H[s[0]]); print('A* estendido rota','-'.join(p),'custo',g,'expandidos',len(o))
for st,g_,h_,f in l: print('  ',st,g_,h_,f)
