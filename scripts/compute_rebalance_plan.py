# -*- coding: utf-8 -*-
"""
Solver guloso de rebalanceamento:
1) Carências e sobras por (filial, produto) via reorder_point
2) Para cada carência: escolhe fonte mais próxima (Haversine) com sobra > 0
3) Aloca veículo mais próximo da **fonte** com capacidade disponível
4) Emite embarques até atender (ou até faltar recurso)

Saídas em outputs/: rebalance_plan.csv, stock_status.csv
"""
import os, copy, json
from scripts.utils import read_csv, write_csv, haversine_km
BASE = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE, "data")
OUT_DIR = os.path.join(BASE, "outputs")
os.makedirs(OUT_DIR, exist_ok=True)

# ---------------------------
# Configurações externas
# ---------------------------
CFG_PATH = os.path.join(BASE, "config.json")
try:
    with open(CFG_PATH, encoding="utf-8") as _cf:
        _cfg = json.load(_cf)
except FileNotFoundError:
    _cfg = {}

AVG_SPEED = float(_cfg.get("avg_speed_kmh", 60.0))
PRIOR = _cfg.get("priorities", {})
CAR_ORDER = PRIOR.get("carencia_order", "need_desc")
SRC_ORDER = PRIOR.get("source_order", "distance_to_dest_asc")
VEH_RULE  = PRIOR.get("vehicle_choice", "closest_to_source")

# ---------------------------
# Carregar dados
# ---------------------------
filiais = read_csv(os.path.join(DATA_DIR, "filiais.csv"))
estoque = read_csv(os.path.join(DATA_DIR, "estoque.csv"))
reorder_points = read_csv(os.path.join(DATA_DIR, "reorder_points.csv"))
veiculos = read_csv(os.path.join(DATA_DIR, "veiculos.csv"))

# Índices rápidos
filiais_by_id = {int(r["filial_id"]): r for r in filiais}
rop_by_pid = {r["produto_id"]: int(r["reorder_point"]) for r in reorder_points}

# ---------------------------
# Construir mapas de estoque
# ---------------------------
estoque_map = {}
for r in estoque:
    fid = int(r["filial_id"])
    pid = r["produto_id"]
    qtd = int(r["qtd"])
    estoque_map.setdefault(fid, {})[pid] = qtd

status_rows = []
carencias = []   # (dest_fid, pid, need)
sobras    = []   # (src_fid, pid, avail)

for fid, produtos in estoque_map.items():
    for pid, qtd in produtos.items():
        rop = rop_by_pid.get(pid, 150)
        if qtd < rop:
            need = rop - qtd
            status = "short"
            carencias.append((fid, pid, need))
        elif qtd > rop:
            avail = qtd - rop
            status = "surplus"
            sobras.append((fid, pid, avail))
        else:
            status = "ok"
        status_rows.append({
            "filial_id": fid,
            "produto_id": pid,
            "qtd": qtd,
            "reorder_point": rop,
            "status": status
        })

# Copias mutáveis
sobras_mut = copy.deepcopy(sobras)
veic_mut = []
for v in veiculos:
    veic_mut.append({
        "veiculo_id": int(v["veiculo_id"]),
        "lat": float(v["lat"]),
        "lon": float(v["lon"]),
        "cap": int(v["capacidade"]),
        "rem": int(v["capacidade"]),
        "filial_proxima_id": int(v["filial_proxima_id"]),
    })

plan_rows = []

# ---------------------------
# Funções auxiliares
# ---------------------------
def escolhe_fontes_ordenadas(dest_fid, pid, sobras_list):
    """Retorna sobras (src_fid, pid, avail, dist_km) ordenadas por distância ao destino."""
    dest = filiais_by_id[dest_fid]
    latd, lond = float(dest["lat"]), float(dest["lon"])
    cand = []
    for (src_fid, spid, avail) in sobras_list:
        if spid != pid or avail <= 0: 
            continue
        src = filiais_by_id[src_fid]
        d = haversine_km(float(src["lat"]), float(src["lon"]), latd, lond)
        cand.append((src_fid, spid, avail, d))
    cand.sort(key=lambda x: x[3], reverse=(SRC_ORDER=="distance_to_dest_desc"))
    return cand

def veiculo_mais_proximo_da_fonte(src_fid):
    """Escolhe veículo mais próximo da fonte com capacidade > 0."""
    src = filiais_by_id[src_fid]
    lats, lons = float(src["lat"]), float(src["lon"])
    best_idx, best_dist = None, float("inf")
    for i, v in enumerate(veic_mut):
        if v["rem"] <= 0:
            continue
        d = haversine_km(lats, lons, v["lat"], v["lon"])
        if d < best_dist:
            best_dist, best_idx = d, i
    return best_idx

# ---------------------------
# Resolver rebalanceamento
# ---------------------------
carencias.sort(key=lambda x: x[2], reverse=(CAR_ORDER=="need_desc"))

for (dest_fid, pid, need) in carencias:
    restante = need
    while restante > 0:
        fontes = escolhe_fontes_ordenadas(dest_fid, pid, sobras_mut)
        if not fontes:
            break
        
        src_fid, _, avail, dist_src_dest = None, None, None, None
        for (sfid, spid, savail, d) in fontes:
            if savail > 0:
                src_fid, avail, dist_src_dest = sfid, savail, d
                break
        if src_fid is None:
            break
        
        v_idx = veiculo_mais_proximo_da_fonte(src_fid)
        if v_idx is None:
            break
        
        v = veic_mut[v_idx]
        embarque = min(restante, avail, v["rem"])
        if embarque <= 0:
            break
        
        restante -= embarque
        for i, (sfid, spid, savail) in enumerate(sobras_mut):
            if sfid == src_fid and spid == pid:
                sobras_mut[i] = (sfid, spid, savail - embarque)
                break
        v["rem"] -= embarque
        
        src = filiais_by_id[src_fid]
        dest = filiais_by_id[dest_fid]
        dist_km = haversine_km(float(src["lat"]), float(src["lon"]), float(dest["lat"]), float(dest["lon"]))
        est_horas = dist_km / max(1e-9, AVG_SPEED)
        
        plan_rows.append({
            "produto_id": pid,
            "from_filial_id": src_fid,
            "from_filial_nome": src["nome"],
            "to_filial_id": dest_fid,
            "to_filial_nome": dest["nome"],
            "qtd": embarque,
            "veiculo_id": v["veiculo_id"],
            "dist_km": round(dist_km, 1),
            "est_horas_60kmh": round(est_horas, 2),
        })
        
    if restante > 0:
        dest = filiais_by_id[dest_fid]
        plan_rows.append({
            "produto_id": pid,
            "from_filial_id": "",
            "from_filial_nome": "",
            "to_filial_id": dest_fid,
            "to_filial_nome": dest["nome"],
            "qtd": f"NEEDS_{restante}",
            "veiculo_id": "",
            "dist_km": "",
            "est_horas_60kmh": "",
        })

# ---------------------------
# Salvar saídas
# ---------------------------
write_csv(os.path.join(OUT_DIR, "stock_status.csv"), status_rows,
          fieldnames=["filial_id","produto_id","qtd","reorder_point","status"])

write_csv(os.path.join(OUT_DIR, "rebalance_plan.csv"), plan_rows,
          fieldnames=["produto_id","from_filial_id","from_filial_nome","to_filial_id","to_filial_nome","qtd","veiculo_id","dist_km","est_horas_60kmh"])

print("Arquivos gerados em outputs/: rebalance_plan.csv e stock_status.csv")