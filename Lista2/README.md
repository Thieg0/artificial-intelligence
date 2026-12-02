# Lista 2 de Inteligencia Artificial (AB2) - UFAL, 2026.2

Codigo das questoes da Lista 2 (Prof. Evandro Costa). O relatorio com as respostas completas esta no documento da disciplina.

| Questao | Arquivo | Tema |
| --- | --- | --- |
| 2 | `q2_knn.py` (+ `dados/q1_base_ampliada.csv`) | KNN com distancia de Hamming na base da Lista 1 |
| 3 | `q3_eliza.py` | Mini-ELIZA (palavras-chave, decomposicao, remontagem) |
| 6 | `q6_fuzzy_irrigacao.py` | Sistema fuzzy Mamdani (scikit-fuzzy) |
| 7 | `q7_rbc_diagnostico.py`, `q7_demo.py` | Raciocinio Baseado em Casos (Retrieve, Reuse, Revise, Retain) |
| 8 | `q8_rede_bayesiana.py` | Rede Bayesiana com pgmpy |
| 9 | `q9_ontologia_livros.py`, `q9_consistencia.py`, `ontologias/livros.owl` | Ontologia OWL 2 + HermiT |
| 10 | `q10_busca.py` | DFS, BFS, UCS e A* |
| 11 | `q11_planejador.py` | Planejador do professor |
| 12 | `q12_agente_llm.py` | Agente LLM com planejador, verificador e explicacao |
| 13 | `q13_atencao.py` | Exemplo numerico de auto-atencao |
| 14 | `q14_kg_demo.py` | Conferencia das consultas Cypher |
| 15 | `q15_pizza_owl.py`, `ontologias/pizzaria.owl` | Ontologia OWL de pizzaria + HermiT |

## Como executar
```
pip install -r requirements.txt
python3 q10_busca.py
python3 q7_demo.py
```
As questoes 9 e 15 usam o reasoner HermiT via Owlready2 e precisam de Java instalado.
A questao 12 funciona offline (interpretador por regras); para usar um LLM defina `MIMO_API_KEY` (Xiaomi MiMo, modelo `mimo-v2.6-pro`), `GEMINI_API_KEY` ou `ANTHROPIC_API_KEY`; `MODELO` troca o nome do modelo.
Os dados medicos (Q7, Q8) sao ficticios, para fins educacionais.
