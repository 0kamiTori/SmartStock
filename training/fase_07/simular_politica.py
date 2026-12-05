"""Fase 7 · Simulación de la política de reposición de la app (SS-12, punto 5).

Ejecutar desde la raíz del proyecto: python training/fase_07/simular_politica.py

No cambia la política ni la app: reproduce la fórmula de core.Store.forecast
    pedido = max(0, ceil(consumo_en_plazo + k*stock_seguridad - stock - pendientes))
con revisión diaria, para varios multiplicadores k del stock de seguridad, y mide servicio
frente a inventario. Demanda sintética nueva (semillas 7000+), mismo generador de la fase 6.
Ventas perdidas: si falta stock, se registra solo lo vendido (venta censurada) y con eso
se pronostica al día siguiente, como ocurriría en la tienda.
"""
import json, hashlib, math, shutil, sys, tempfile, time, platform
from pathlib import Path
from datetime import date, timedelta
from multiprocessing import Pool
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / 'training' / 'fase_06')]
import core
import generar_periodo_sintetico as gen

MODELS = ['mean_28', 'ridge', 'decision_tree', 'random_forest']
K_VALUES = [0.0, 0.5, 1.0, 1.5, 2.0]
REPLICAS = 20
ORIGIN = date(2026, 10, 9)
EVAL_FROM = 15      # índice de día (0 = 10/10); se descartan 15 días de arranque
SEED_BASE = 7000


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def lead_forecast(history, sku, name, model, origin, lead):
    """Suma de los primeros `lead` días del pronóstico recursivo; igual que core.Store.forecast."""
    h = dict(history)
    if name == 'mean_28':
        return lead * float(np.mean([h[origin - timedelta(days=i)] for i in range(28)]))
    total = 0.0
    for i in range(1, lead + 1):
        day = origin + timedelta(days=i)
        qty = core.predict(model, core.features(sku, h, day))
        h[day] = qty
        total += qty
    return total


def order_qty(lead_cons, k, safety, stock, pending):
    return max(0, math.ceil(lead_cons + k * safety - stock - pending))


def load_context():
    models = {n: json.loads((ROOT / f'models/{n}.json').read_text(encoding='utf-8')) for n in MODELS[1:]}
    leads = {k: int(v) for k, v in json.loads((ROOT / 'data/lead_times.json').read_text()).items()}
    cat = pd.read_csv(ROOT / 'data/catalogo_parametros.csv').set_index('sku')
    raw = pd.read_csv(ROOT / 'data/serie_diaria_sku.csv').dropna(subset=['sales_qty'])
    real = {s: {date.fromisoformat(d): float(v) for d, v in zip(g.date, g.sales_qty)} for s, g in raw.groupby('sku')}
    stock0 = {s: float(g.loc[g.date == ORIGIN.isoformat(), 'ending_stock_balance'].iloc[0]) for s, g in raw.groupby('sku')}
    return models, leads, cat, real, stock0


def check_parity(ctx):
    """El primer pedido simulado (k=1, sin pendientes) debe ser igual a la sugerencia de la app."""
    models, leads, cat, real, stock0 = ctx
    tmp = Path(tempfile.mkdtemp())
    try:
        for d in ['data', 'models']:
            shutil.copytree(ROOT / d, tmp / d)
        store = core.Store(tmp)
        for name in MODELS:
            for sku in sorted(real):
                app = store.forecast(sku, name)['suggested_order']
                cons = lead_forecast(real[sku], sku, name, models.get(name), ORIGIN, leads[sku])
                mine = order_qty(cons, 1.0, float(cat.loc[sku, 'safety_stock']), stock0[sku], 0.0)
                assert app == mine, (name, sku, app, mine)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def simulate_one(args):
    s_index, scenario, rep = args
    models, leads, cat, real, stock0 = load_context()
    params = gen.calibrate(pd.read_csv(ROOT / 'training/datos_preparados/serie_diaria_sku.csv', parse_dates=['date']))
    demand = pd.DataFrame(gen.generate(params, scenario, rep, SEED_BASE + 100 * s_index + rep),
                          columns=['scenario', 'replica', 'sku', 'date', 'sales_qty'])
    rows = []
    for sku, g in demand.groupby('sku'):
        dem = g.sales_qty.to_numpy(float)
        L = leads[sku]; ss = float(cat.loc[sku, 'safety_stock'])
        for name in MODELS:
            for k in K_VALUES:
                hist = dict(real[sku]); stock = stock0[sku]
                arrivals = {}  # índice de día -> unidades que llegan al inicio de ese día
                m = dict(demand=0.0, sales=0.0, lost=0.0, stockout_days=0, on_hand_sum=0.0,
                         over_max_days=0, orders=0, units_ordered=0.0, days=0)
                # pedido al cierre del 09/10 (origen real), igual que la app
                pending = 0.0
                q = order_qty(lead_forecast(hist, sku, name, models.get(name), ORIGIN, L), k, ss, stock, pending)
                if q > 0:
                    arrivals[L] = arrivals.get(L, 0) + q
                for i in range(len(dem)):
                    stock += arrivals.pop(i, 0)
                    sold = min(dem[i], stock); lost = dem[i] - sold; stock -= sold
                    day = ORIGIN + timedelta(days=i + 1)
                    hist[day] = sold  # la app solo ve ventas registradas
                    pending = float(sum(v for j, v in arrivals.items() if j > i))
                    q = order_qty(lead_forecast(hist, sku, name, models.get(name), day, L), k, ss, stock, pending)
                    if q > 0:
                        arrivals[i + 1 + L] = arrivals.get(i + 1 + L, 0) + q
                    if i >= EVAL_FROM:
                        m['demand'] += dem[i]; m['sales'] += sold; m['lost'] += lost
                        m['stockout_days'] += int(lost > 0); m['on_hand_sum'] += stock
                        m['over_max_days'] += int(stock > float(cat.loc[sku, 'max_stock']))
                        m['orders'] += int(q > 0); m['units_ordered'] += q; m['days'] += 1
                rows.append({'scenario': scenario, 'replica': rep, 'sku': sku, 'model': name, 'k': k, **m})
    return rows


def main():
    started = time.time()
    protocol = json.loads((BASE / 'protocolo_fase07.json').read_text(encoding='utf-8'))
    for f, h in protocol['huellas'].items():
        assert sha(ROOT / f) == h, f'{f} distinto al congelado'
    ctx = load_context()
    check_parity(ctx)
    tasks = [(i, s, r) for i, s in enumerate(gen.SCENARIOS) for r in range(REPLICAS)]
    with Pool(min(32, len(tasks))) as pool:
        rows = [row for part in pool.map(simulate_one, tasks) for row in part]
    d = pd.DataFrame(rows)
    cat = ctx[2]
    d['avg_on_hand'] = d.on_hand_sum / d.days
    d['inventory_value'] = d.avg_on_hand * d.sku.map(cat.unit_cost)
    d['ordering_cost'] = d.orders * d.sku.map(cat.ordering_cost)
    d.to_csv(BASE / 'simulacion_por_sku.csv', index=False)

    # Agregado por réplica (12 SKU) y luego media e intervalo 2,5-97,5 % entre réplicas.
    rep = d.groupby(['scenario', 'model', 'k', 'replica']).agg(
        demand=('demand', 'sum'), sales=('sales', 'sum'), lost=('lost', 'sum'),
        stockout_days=('stockout_days', 'sum'), sku_days=('days', 'sum'),
        avg_on_hand=('avg_on_hand', 'sum'), inventory_value=('inventory_value', 'sum'),
        orders=('orders', 'sum'), ordering_cost=('ordering_cost', 'sum'), over_max_days=('over_max_days', 'sum')).reset_index()
    rep['fill_rate'] = rep.sales / rep.demand
    rep['stockout_day_rate'] = rep.stockout_days / rep.sku_days
    rep['over_max_rate'] = rep.over_max_days / rep.sku_days
    out = []
    for (scenario, model, k), g in rep.groupby(['scenario', 'model', 'k']):
        row = {'scenario': scenario, 'model': model, 'k': k}
        for col in ['fill_rate', 'lost', 'stockout_day_rate', 'avg_on_hand', 'inventory_value', 'orders', 'ordering_cost', 'over_max_rate']:
            row[col] = float(g[col].mean())
            row[col + '_p2.5'] = float(g[col].quantile(0.025)); row[col + '_p97.5'] = float(g[col].quantile(0.975))
        out.append(row)
    res = pd.DataFrame(out)
    res.to_csv(BASE / 'curva_servicio_inventario.csv', index=False)
    targets = {}
    for (scenario, model), g in res.groupby(['scenario', 'model']):
        targets[f'{scenario}|{model}'] = {f'k_min_servicio_{round(t*100)}': (float(g.loc[g.fill_rate >= t, 'k'].min()) if (g.fill_rate >= t).any() else None)
                                          for t in protocol['lectura']['servicios_de_referencia']}
    summary = {'k_minimo_por_objetivo': targets, 'paridad_con_app': True, 'filas_por_sku': len(d),
               'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__,
               'segundos': round(time.time() - started, 1)}
    (BASE / 'resumen_fase07.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
