# Shell SBC — shell genérico para sistemas baseados em conhecimento (Questão 5)

Ferramenta **independente de domínio**: o conhecimento vive só nos arquivos `bases/*.json`.

## Arquitetura (mapeamento para o diagrama da lista)

| Módulo da arquitetura | Arquivo |
|---|---|
| Base de conhecimento (fatos + regras SE…ENTÃO) e **editor** (criar/editar/excluir, validação, import/export JSON) | `base_conhecimento.py` + aba *Editor* (`static/`) e rotas `/api/bases` em `app.py` |
| Engenho de inferência: **frente, trás e misto** | `motor_inferencia.py` |
| **Explicação**: Por quê? · Como? · Por que não? · trilha | `explicacao.py` |
| **Interface** com diálogo em linguagem natural | `interface_nl.py` (NL), `dialogo.py` (controlador), `app.py` + `static/` (web) |

## Executar

```bash
pip install flask
python3 app.py            # http://127.0.0.1:5000
python3 -m unittest discover -s testes -v      # 56 testes
```

## Bases de exemplo (`bases/`)
* `animais.json` — classificação de animais (2 níveis de encadeamento).
* `diagnostico_computador.json` — sintomas → causa → ação (3 níveis).
* `risco_credito.json` — as 7 regras da árvore C4.5 da questão 1 (verificadas contra os 30 exemplos nos testes).

## Formato de regra
`R1: SE tem_penas = sim E voa = sim ENTÃO classe = ave` — operadores `= != < <= > >=`, conectivo `E`
(maiúsculo); valores com espaços são aceitos (use aspas se o valor contiver ` E `).

## Decisões de projeto e limites
* Atributos com um único valor por vez; lógica booleana (sem fatores de certeza).
* Resolução de conflitos no encadeamento para frente: prioridade → especificidade → ordem; refração (cada regra dispara uma vez).
* Backward: submetas por regra candidata, tentadas por prioridade → especificidade → ordem; regra com condição já sabidamente falsa é descartada sem perguntar nada. Atributo sem regra e *perguntável* gera pergunta. Detecta ciclos.
* Misto: satura para frente com os fatos disponíveis e repete após cada resposta do usuário.
* Sem manutenção de verdade: um fato já usado em deduções não pode ser alterado na mesma consulta (reinicie).
* A interpretação de linguagem natural é feita por regras e pelo vocabulário da própria base (não usa modelo de linguagem).
