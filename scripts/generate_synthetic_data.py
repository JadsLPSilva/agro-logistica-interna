# -*- coding: utf-8 -*-
"""
Gera dados sintéticos para a rede de filiais no Mato Grosso.
- Filiais: nomes e coordenadas realistas (aproximadas)
- Produtos: 4 itens
- Estoque por (filial, produto): 50–300 unidades
- Pontos de ressuprimento (por produto): 150–220 unidades
- Veículos: 30, posições próximas a filiais, capacidade 30–100
"""
import os, csv, random

BASE = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE, "data")

random.seed(42)

filiais = [
    # nome, lat, lon (aprox)
    ("Cuiabá", -15.601, -56.097),
    ("Sinop", -11.860, -55.509),
    ("Sorriso", -12.542, -55.721),
    ("Rondonópolis", -16.467, -54.638),
    ("Lucas do Rio Verde", -13.058, -55.905),
    ("Primavera do Leste", -15.561, -54.282),
    ("Tangará da Serra", -14.622, -57.494),
    ("Nova Mutum", -13.839, -56.074),
    ("Alta Floresta", -9.870, -56.083),
    ("Campo Novo do Parecis", -13.669, -57.890),
]

produtos = [
    ("P01", "Inseticida A"),
    ("P02", "Herbicida B"),
    ("P03", "Fungicida C"),
    ("P04", "Adjuvante D"),
]

# --- filiais.csv
with open(os.path.join(DATA_DIR, "filiais.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["filial_id", "nome", "lat", "lon"])
    for i, (nome, lat, lon) in enumerate(filiais, start=1):
        w.writerow([i, nome, lat, lon])

# --- reorder_points.csv (por produto, único p/ todas as filiais na PoC)
with open(os.path.join(DATA_DIR, "reorder_points.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["produto_id", "produto_nome", "reorder_point"])
    for pid, pname in produtos:
        w.writerow([pid, pname, random.randint(150, 220)])

# --- estoque.csv
with open(os.path.join(DATA_DIR, "estoque.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["filial_id", "produto_id", "qtd"])
    for i in range(1, len(filiais)+1):
        for pid, _ in produtos:
            w.writerow([i, pid, random.randint(50, 300)])

# --- veiculos.csv
veic_rows = []
veh_id = 1
for i, (nome, lat, lon) in enumerate(filiais, start=1):
    # 3 veículos por filial em média
    for _ in range(3):
        # coloca o veículo por perto (desvio pequeno)
        dlat = random.uniform(-0.05, 0.05)
        dlon = random.uniform(-0.05, 0.05)
        cap = random.choice([30, 40, 50, 60, 80, 100])
        veic_rows.append([veh_id, i, round(lat+dlat, 5), round(lon+dlon, 5), cap])
        veh_id += 1

with open(os.path.join(DATA_DIR, "veiculos.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["veiculo_id", "filial_proxima_id", "lat", "lon", "capacidade"])
    w.writerows(veic_rows)

print("Dados sintéticos gerados em data/")
