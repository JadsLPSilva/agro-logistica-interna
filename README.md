# Logística interna (Agro) — Rebalanceamento de estoque via GPS

Projeto de **prova de conceito** (PoC) para redistribuir produtos entre filiais de uma empresa do agro no Mato Grosso,
**aproveitando a frota já em movimento** (posições via GPS).

*Este projeto nasceu de conversas com consultores do agro em Sinop, que enfrentam o desafio de redistribuir produtos entre filiais devido à falta ou má alocação de estoques. A proposta aqui é uma solução simples e rápida; uma possível evolução seria incorporar a demanda prevista a partir de fatores climáticos, como distribuição de chuvas ou períodos prolongados de seca.*

> **Objetivo**: quando uma filial estiver abaixo do estoque mínimo de segurança para um produto, sugerir retiradas de filiais com **sobra**
> e alocar **veículos próximos** para fazer o transporte com **menor custo/distância** possível.

## Como funciona (resumo)

1. **Dados de entrada** (em `data/`):
   - `filiais.csv`: id, nome e coordenadas de cada filial (lat/lon).
   - `estoque.csv`: quantidade atual por filial e produto.
   - `reorder_points.csv`: ponto de ressuprimento por produto (estoque alvo mínimo).
   - `veiculos.csv`: veículos, coordenadas atuais (lat/lon) e capacidade de carga.

2. **Detecção de carência/sobra**
   - Carência: `max(0, ponto_ressuprimento - estoque_atual)`
   - Sobra: `max(0, estoque_atual - ponto_ressuprimento)`

3. **Matching + alocação de veículos**
   - Para cada carência, seleciona fontes com sobra do **mesmo produto**.
   - **Custo** = distância geodésica (Haversine) entre filiais (km).
   - **Heurística gulosa**: pega a fonte **mais próxima** e aloca o **veículo mais próximo da fonte** com capacidade disponível.
   - Se não houver capacidade suficiente, divide em múltiplos embarques.

4. **Saídas** (em `outputs/`):
   - `rebalance_plan.csv`: plano de transporte (de/para, produto, quantidade, veículo, distância estimada e tempo).  
   - `stock_status.csv`: status de cada (filial, produto): `short|ok|surplus`.

Exemplo de `rebalance_plan.csv` (saída simplificada):

| origem   | destino  | produto      | qtd | veiculo     | distancia_km | tempo_h |
|----------|----------|--------------|-----|-------------|--------------|---------|
| Filial A | Filial B | herbicida_X  | 120 | CAMINHAO_01 | 85.3         | 1.6     |
| Filial C | Filial A | fungicida_Y  | 60  | CAMINHAO_02 | 42.7         | 0.9     |

> Observação: a heurística é simples e **não garante globalmente o custo mínimo**. Para resultados ótimos, você pode
> substituir o _matching_ por um **min-cost flow** (ex.: `networkx` + `min_cost_flow`) ou um modelo `Pyomo/PuLP/OR-Tools`.

## Instalação e execução

O projeto foi escrito em **Python puro (sem dependências externas)** para facilitar a execução.

```bash
# 1) (Opcional) criar um ambiente virtual
# python -m venv .venv && source .venv/bin/activate

# 2) Gerar dados sintéticos (ou edite os CSVs em data/)
python scripts/generate_synthetic_data.py

# 3) Rodar o solver guloso
python scripts/compute_rebalance_plan.py
```

Após a execução, verifique `outputs/rebalance_plan.csv` e `outputs/stock_status.csv`.

## Stack / Ferramentas

- Python (pandas, numpy)
- SQL (DuckDB/Postgres)
- pytest (testes)
- NetworkX (grafos, min-cost flow)
- OR-Tools (otimização)
- Power BI (dashboard)
- Docker (deploy)

## Estrutura

```
agro-logistica-interna/
├─ data/
│  ├─ filiais.csv
│  ├─ estoque.csv
│  ├─ reorder_points.csv
│  └─ veiculos.csv
├─ scripts/
│  ├─ generate_synthetic_data.py
│  ├─ compute_rebalance_plan.py
│  └─ utils.py
└─ outputs/
   ├─ rebalance_plan.csv
   └─ stock_status.csv
```


## Extensões (roadmap)

- **Previsão de demanda** por filial e produto (ex.: clima, área plantada, histórico).
- **Fluxo de custo mínimo** (óptimo): `networkx` / `Pyomo` / `PuLP` / `OR-Tools`.
- **Janelas de tempo** e **restrições operacionais** (horário de coleta/entrega).
- **Integração** com Power BI (carregar `rebalance_plan.csv` para mapa).
- **RTLS**: disparar sugestões **em tempo real** conforme a frota se move.

```
### Extensão — Previsão de demanda condicional ao clima

1. **Dados de clima**
   - Adicionar tabelas:
     - `clima_historico` (regiao/filial_id, data, chuva_mm, temp_media, umidade, ventos...)
     - `clima_previsao` (regiao/filial_id, data, mesmas_variaveis...)
   - Chave de junção: regiao/filial_id + data (ou semana ISO).

2. **Engenharia de atributos**
   - Janelas móveis e acumulados: `chuva_7d`, `chuva_14d`, `temp_media_7d`, `umidade_7d`.
   - GDD (graus-dia) simples: `sum(max(0, temp_media - base))` (base ~10°C, ajustável).
   - Defasagens: variáveis climáticas de t-1…t-2 semanas.
   - (Opcional) Fenologia: campo `fase_soja` por região/tempo.

3. **Targets e agregação**
   - Agregar uso do produto por `regiao/filial_id × semana` (ex.: L/semana).
   - Se não houver uso real, usar proxy: vendas/aplicações registradas.

4. **Modelagem (baseline + ML)**
   - Baseline: Regressão (Ridge) → métrica: MAE/R².
   - ML: RandomForest/GradientBoosting para previsão de quantidade (regressão).
   - Saída derivada: classe de risco (baixa/média/alta) via quantis.

5. **Integração na pipeline**
   - Novo estágio em `src/automation/run_pipeline.py`:
     1. `fetch_clima()` (mock/sintético no MVP)
     2. `make_features()` → salva `data/features_semanais.csv`
     3. `train_or_update_model()` → salva `models/model.pkl` + métricas
     4. `predict_next_7d()` → salva `data/previsao_uso.csv` e `data/risco_regional.csv`

6. **Outputs para operação**
   - `data/previsao_uso.csv`: regiao/filial_id, semana, uso_previsto
   - `data/risco_regional.csv`: regiao/filial_id, risco (baixa/média/alta)
   - Conectar risco à lógica de priorização no transbordo (produtos críticos ↑ prioridade).

7. **Automação**
   - Cron/DAG: rodar diário às 06:00 (America/Cuiaba): atualizar clima → prever → gravar CSV.
   - Logar MAE/R² do último treino e importância de variáveis.
```

## 📌 Author
Jadson Lucas Portela Silva
