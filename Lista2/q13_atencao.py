import numpy as np
np.set_printoptions(precision=3, suppress=True)
tokens=['o','gato','dorme']
X=np.array([[1,0,1,0],[0,2,0,1],[1,1,0,1]],float)          # embeddings (d_model=4), ja somados a posicao
Wq=np.array([[1,0],[0,1],[1,0],[0,1]],float)
Wk=np.array([[0,1],[1,0],[0,1],[1,0]],float)
Wv=np.array([[1,0],[0,1],[1,1],[0,0]],float)
Q,K,V=X@Wq,X@Wk,X@Wv; dk=Wq.shape[1]
S=Q@K.T/np.sqrt(dk)
def softmax(z): e=np.exp(z-z.max(1,keepdims=True)); return e/e.sum(1,keepdims=True)
A=softmax(S); Z=A@V
print('Q\n',Q,'\nK\n',K,'\nV\n',V,'\nQK^T/sqrt(dk)\n',S,'\nAtencao (softmax)\n',A,'\nSaida Z=AV\n',Z)
# mascara causal (decoder)
M=np.triu(np.full((3,3),-1e9),1); Ac=softmax(S+M); print('Atencao causal\n',Ac,'\nSaida causal\n',Ac@V)
