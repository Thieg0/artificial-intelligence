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
| 14 | `q14_kg_demo.py`, `cypher/q14_grafo.cypher` | Grafo de conhecimento: consultas Cypher (Neo4j) e conferencia em Python |
| 15 | `q15_pizza_owl.py`, `ontologias/pizzaria.owl` | Ontologia OWL de pizzaria + HermiT |

## Como executar
```
pip install -r requirements.txt
python3 q10_busca.py
python3 q7_demo.py
```
As questoes 9 e 15 usam o reasoner HermiT via Owlready2 e precisam de Java instalado.
A questao 12 funciona offline (interpretador por regras). Para usar um LLM, defina uma das chaves abaixo (a primeira encontrada vence: MiMo, Gemini, Claude); `MODELO` troca o nome do modelo.
- `GEMINI_API_KEY`: Google Gemini pelo endpoint compativel com OpenAI. Modelo padrao `gemini-3.5-flash-lite` (o `gemini-2.5-flash` nao esta mais disponivel para contas novas).
- `MIMO_API_KEY`: Xiaomi MiMo, modelo padrao `mimo-v2.6-pro`. Chaves `sk-` usam a URL padrao; chaves `tp-` (Token Plan) exigem `MIMO_BASE_URL` com a URL da sua pagina do plano (por exemplo `https://token-plan-sgp.xiaomimimo.com/v1`).
- `ANTHROPIC_API_KEY`: Claude (assinatura Pro nao inclui API; a chave vem do Console).

O prompt do agente inclui um perfil do usuario (inicio do expediente, duracoes e prioridades padrao), porque sem ele o modelo inventa a janela de tempo.

## Questao 14 no Neo4j (Docker)
```
docker run -d --name neo4j -p 7474:7474 -p 7687:7687 -e NEO4J_AUTH=neo4j/<senha> neo4j:5
# espere o banco iniciar (docker logs neo4j), depois, a partir da raiz do repositorio:
cat Lista2/cypher/q14_grafo.cypher | docker exec -i neo4j cypher-shell -u neo4j -p <senha>
```
O script recria o grafo e roda as 3 consultas; os resultados esperados estao nos comentarios do arquivo. Para ver o grafo, abra http://localhost:7474 e rode `MATCH (n)-[r]->(m) RETURN n, r, m;`.

## Ontologias no Protege
`ontologias/livros.owl` (Q9) e `ontologias/pizzaria.owl` (Q15) abrem direto no Protege. Escolha o reasoner HermiT (menu Reasoner), clique em Start reasoner e ligue a visao Inferred para ver a hierarquia e as instancias inferidas.

Os dados medicos (Q7, Q8) sao ficticios, para fins educacionais.
