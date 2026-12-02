// Questao 14 - grafo de disciplinas (Neo4j). Rode inteiro: cat cypher/q14_grafo.cypher | docker exec -i neo4j cypher-shell -u neo4j -p <senha>
MATCH (n) DETACH DELETE n;

// Criacao
CREATE (alg:Disciplina {id:'Algoritmos'}), (c1:Disciplina {id:'Calculo1'}),
       (ed:Disciplina {id:'EstruturasDados'}), (pr:Disciplina {id:'Probabilidade'}),
       (ia:Disciplina {id:'IA'}), (am:Disciplina {id:'AprendizadoMaquina'}),
       (ed)-[:TEM_PRE_REQUISITO]->(alg), (pr)-[:TEM_PRE_REQUISITO]->(c1),
       (ia)-[:TEM_PRE_REQUISITO]->(ed), (ia)-[:TEM_PRE_REQUISITO]->(pr),
       (am)-[:TEM_PRE_REQUISITO]->(ia),
       (ana:Aluno {nome:'Ana'}), (bruno:Aluno {nome:'Bruno'}), (carla:Aluno {nome:'Carla'}),
       (ana)-[:CURSOU]->(alg), (ana)-[:CURSOU]->(ed), (ana)-[:CURSOU]->(c1), (ana)-[:CURSOU]->(pr),
       (bruno)-[:CURSOU]->(alg), (bruno)-[:CURSOU]->(c1),
       (carla)-[:CURSOU]->(alg), (carla)-[:CURSOU]->(ed), (carla)-[:CURSOU]->(c1),
       (carla)-[:CURSOU]->(pr), (carla)-[:CURSOU]->(ia);

// Inferencia 1 - pre-requisitos transitivos de AprendizadoMaquina
// esperado: IA, EstruturasDados, Probabilidade, Algoritmos, Calculo1
MATCH (d:Disciplina {id:'AprendizadoMaquina'})-[:TEM_PRE_REQUISITO*1..]->(p)
RETURN DISTINCT p.id;

// Inferencia 2 - o que cada aluno pode cursar
// esperado: Ana -> IA; Bruno -> EstruturasDados, Probabilidade; Carla -> AprendizadoMaquina
MATCH (a:Aluno), (d:Disciplina)
WHERE NOT (a)-[:CURSOU]->(d)
  AND ALL(p IN [(d)-[:TEM_PRE_REQUISITO]->(x) | x] WHERE (a)-[:CURSOU]->(p))
RETURN a.nome, collect(d.id) AS podeCursar;

// Inferencia 3 - recomendacao para Bruno por colegas (esperado: EstruturasDados 2, Probabilidade 2)
MATCH (b:Aluno {nome:'Bruno'})-[:CURSOU]->(:Disciplina)<-[:CURSOU]-(o:Aluno)-[:CURSOU]->(d:Disciplina)
WHERE NOT (b)-[:CURSOU]->(d)
  AND ALL(p IN [(d)-[:TEM_PRE_REQUISITO]->(x) | x] WHERE (b)-[:CURSOU]->(p))
RETURN d.id, count(DISTINCT o) AS colegas ORDER BY colegas DESC;
