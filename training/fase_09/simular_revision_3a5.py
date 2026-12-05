"""Fase 9 · Elección del multiplicador k del stock de seguridad para la app.

Ejecutar desde la raíz:  python training/fase_09/simular_revision_3a5.py seleccion
                         python training/fase_09/simular_revision_3a5.py confirmacion

Datos del usuario (04/12/2026): objetivo 90 % de servicio EN CADA PRODUCTO; pedidos cada 3 a 5
días; el pedido llega el día del plazo (t+L). Método de pronóstico: mean_28 (vigente en la app).
Política A = fórmula actual de la app (cubre L días). Política B = variante informativa que cubre
L + días hasta la siguiente revisión (no se implementa sin aprobación aparte).
"""
import json, hashlib, sys, time, platform
from pathlib import Path
from datetime import timedelta
from multiprocessing import Pool
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path[:0] = [str(ROOT / 'training' / 'fase_07')]
import simular_politica as f7
gen = f7.gen

MODEL = 'mean_28'
K_VALUES = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0]
REGIMES = ['R3', 'R4', 'R5', 'R3a5']
POLICIES = ['A_actual', 'B_plazo_mas_revision']
REPLICAS = 20
SEEDS = {'seleccion': 9000, 'confirmacion': 9500}
TARGET = 0.90


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def review_days(regime, seed, n):
    """Índices de día (0 = 10/10) en cuyo cierre se pide; el origen (índice -1) siempre pide."""
    if regime == 'R3a5':
        rng = np.random.default_rng(seed + 50_000)
        days, t = [], -1
        while t < n:
            t += int(rng.integers(3, 6)); days.append(t)
        return [d for d in days if d < n]
    R = int(regime[1:])
    return [i for i in range(n) if (i + 1) % R == 0]


def simulate_one(args):
    stage, k_values, s_index, scenario, rep = args
    models, leads, cat, real, stock0 = f7.load_context()
    params = gen.calibrate(pd.read_csv(ROOT / 'training/datos_preparados/serie_diaria_sku.csv', parse_dates=['date']))
    seed = SEEDS[stage] + 100 * s_index + rep
    demand = pd.DataFrame(gen.generate(params, scenario, rep, seed),
                          columns=['scenario', 'replica', 'sku', 'date', 'sales_qty'])
    rows = []
    for sku, g in demand.groupby('sku'):
        dem = g.sales_qty.to_numpy(float); n = len(dem)
        L = leads[sku]; ss = float(cat.loc[sku, 'safety_stock'])
        for regime in REGIMES:
            rdays = review_days(regime, seed, n)
            rset = set(rdays)
            seq = [-1] + rdays
            # días hasta la siguiente revisión (solo lo usa B); la última repite el intervalo previo
            nxt = {d: (seq[j + 1] - d if j + 1 < len(seq) else seq[j] - seq[j - 1]) for j, d in enumerate(seq)}
            for policy in POLICIES:
                for k in k_values:
                    hist = dict(real[sku]); stock = stock0[sku]; arrivals = {}
                    m = dict(demand=0.0, sales=0.0, lost=0.0, on_hand_sum=0.0, orders=0, days=0)

                    def order(day, i, stock, pending):
                        cover = L + (nxt[i] if policy.startswith('B') else 0)
                        return f7.order_qty(f7.lead_forecast(hist, sku, MODEL, None, day, cover), k, ss, stock, pending)

                    q = order(f7.ORIGIN, -1, stock, 0.0)
                    if q > 0:
                        arrivals[L - 1] = arrivals.get(L - 1, 0) + q
                    for i in range(n):
                        stock += arrivals.pop(i, 0)
                        sold = min(dem[i], stock); lost = dem[i] - sold; stock -= sold
                        day = f7.ORIGIN + timedelta(days=i + 1)
                        hist[day] = sold
                        q = 0
                        if i in rset:
                            pending = float(sum(v for j, v in arrivals.items() if j > i))
                            q = order(day, i, stock, pending)
                            if q > 0:
                                arrivals[i + L] = arrivals.get(i + L, 0) + q
                        if i >= f7.EVAL_FROM:
                            m['demand'] += dem[i]; m['sales'] += sold; m['lost'] += lost
                            m['on_hand_sum'] += stock; m['orders'] += int(q > 0); m['days'] += 1
                    rows.append({'stage': stage, 'scenario': scenario, 'replica': rep, 'sku': sku,
                                 'regime': regime, 'policy': policy, 'k': k, **m})
    return rows


def run(stage, k_values):
    tasks = [(stage, k_values, i, s, r) for i, s in enumerate(gen.SCENARIOS) for r in range(REPLICAS)]
    with Pool(min(32, len(tasks))) as pool:
        return pd.DataFrame([row for part in pool.map(simulate_one, tasks) for row in part])


def per_sku(d, cat):
    keys = ['policy', 'regime', 'scenario', 'k', 'sku']
    s = d.groupby(keys).agg(demand=('demand', 'sum'), sales=('sales', 'sum'), on_hand=('on_hand_sum', 'sum'),
                            days=('days', 'sum'), orders=('orders', 'sum')).reset_index()
    s['fill_rate'] = s.sales / s.demand
    s['avg_on_hand'] = s.on_hand / s.days * REPLICAS  # inventario medio por réplica (suma de SKU tras agregar)
    s['inventory_value'] = s.on_hand / s.days * REPLICAS * s.sku.map(cat.unit_cost)
    return s


def summary_table(s):
    t = s.groupby(['policy', 'regime', 'scenario', 'k']).agg(
        min_sku_fill=('fill_rate', 'min'), inventory_value=('inventory_value', 'sum'),
        orders=('orders', 'sum')).reset_index()
    t['inventory_value'] /= REPLICAS; t['orders'] /= REPLICAS
    return t


def main():
    stage = sys.argv[1]
    started = time.time()
    protocol = json.loads((BASE / 'protocolo_fase09.json').read_text(encoding='utf-8'))
    for f, h in protocol['huellas'].items():
        assert sha(ROOT / f) == h, f'{f} distinto al congelado'
    ctx = f7.load_context(); f7.check_parity(ctx); cat = ctx[2]
    if stage == 'seleccion':
        k_values = K_VALUES
    else:
        sel = json.loads((BASE / 'resultado_seleccion.json').read_text(encoding='utf-8'))
        k_values = [sel['k_elegido_A']]
    d = run(stage, k_values)
    s = per_sku(d, cat); t = summary_table(s)
    s.to_csv(BASE / f'servicio_por_sku_{stage}.csv', index=False)
    t.to_csv(BASE / f'resumen_{stage}.csv', index=False)
    out = {'etapa': stage, 'filas': len(d), 'python': platform.python_version(), 'numpy': np.__version__,
           'pandas': pd.__version__}
    for policy in POLICIES:
        g = t[t.policy == policy]
        ok = [k for k in k_values if (g[g.k == k].min_sku_fill >= TARGET).all()]
        out[f'k_min_cada_sku_90_{policy}'] = min(ok) if ok else None
    if stage == 'seleccion':
        out['k_elegido_A'] = out['k_min_cada_sku_90_A_actual']
        out['nota'] = 'k_elegido_A se aplica a la app (aprobado por el usuario 04/12/2026). B es informativa.'
        (BASE / 'resultado_seleccion.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    else:
        out['confirma'] = out['k_min_cada_sku_90_A_actual'] is not None
        (BASE / 'resultado_confirmacion.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    out['segundos'] = round(time.time() - started, 1)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
