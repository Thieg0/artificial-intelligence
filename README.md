# Inteligência Artificial — UFAL, 2026.2

Código das listas de exercícios da disciplina de Inteligência Artificial (Instituto de Computação, Universidade Federal de Alagoas), Prof. Evandro Costa. Autor: Thiego Macena Santos (Engenharia de Computação).

Os relatórios com as respostas completas de cada lista ficam em documentos à parte. Este repositório guarda o código que os sustenta, para que os resultados possam ser reproduzidos.

## Conteúdo

| Pasta | Lista | O que tem |
| --- | --- | --- |
| [`Lista1/`](Lista1) | Lista 1 (AB1) | Aprendizado supervisionado: árvores de decisão (ID3, C4.5, CART) implementadas do zero, scikit-learn, IBM HR Attrition, regras PRISM e um shell de sistema baseado em conhecimento (`shell_sbc/`). |
| [`Lista2/`](Lista2) | Lista 2 (AB2) | Representação de conhecimento e raciocínio: KNN, ELIZA, lógica fuzzy, raciocínio baseado em casos, rede bayesiana, ontologias OWL com HermiT, busca (DFS, BFS, UCS, A*), planejador, agente com LLM, atenção em Transformers, grafo de conhecimento (Cypher/Neo4j). |

Cada pasta tem o seu próprio `README.md`, com a tabela questão por arquivo e as instruções de execução.

## Como executar

Cada lista tem o seu `requirements.txt`. Em Ubuntu e Debian recentes, o `pip` global é bloqueado (erro `externally-managed-environment`); use um ambiente virtual:

```
cd Lista2
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python3 q10_busca.py
```

Requisitos extras:
- **Java**, para o reasoner HermiT usado nas questões 9 e 15 da Lista 2.
- **Docker**, só se quiser repetir a questão 14 no Neo4j (passo a passo em `Lista2/README.md`).
- **Chave de API** (MiMo, Gemini ou Claude), só se quiser rodar a questão 12 da Lista 2 com um LLM real; sem chave, ela roda em modo offline.

## Observações

- Os dados médicos usados nas questões 7 e 8 da Lista 2 são fictícios, para fins educacionais.
- Nenhuma chave de API é guardada no repositório; elas são lidas de variáveis de ambiente.
