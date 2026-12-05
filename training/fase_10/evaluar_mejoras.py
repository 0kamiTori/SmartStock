"""Fase 10 · Mejoras opcionales: método híbrido, fórmula plazo + revisión y stock de seguridad por SKU.

Ejecutar desde la raíz:
    python training/fase_10/evaluar_mejoras.py hibrido        # parte A (una etapa, regla de la fase 6)
    python training/fase_10/evaluar_mejoras.py seleccion      # parte B, selección (semillas 12000+)
    python training/fase_10/evaluar_mejoras.py confirmacion   # parte B, confirmación (semillas 12500+)
"""
import json, hashlib, sys, time, platform
from pathlib import Path
from datetime import date, timedelta
from multiprocessing import Pool
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path[:0] = [str(ROOT / 'training' / 'fase_07'), str(ROOT / 'training' / 'fase_06')]
import simular_politica as f7          # carga core y el generador de la fase 6
import evaluar_fase06 as f6
gen = f7.gen

ADI_LIMIT = 1.32                        # intervalo medio entre ventas > 1,32 días -> intermitente
ORIGINS = [date.fromisoformat(o) for o in ['2026-10-09', '2026-10-23', '2026-11-06', '2026-11-20', '2026-12-04']]
K_VALUES = [0.0, 0.25, 0.5, 0.75, 1.0, 1.25, 1.5, 1.75, 2.0, 2.5, 3.0]
REGIMES = ['R3', 'R4', 'R5', 'R3a5']
POLICIES = ['A', 'B']                   # A: consumo en L días (app); B: consumo en L + días hasta la siguiente revisión
SEEDS = {'hibrido': 12200, 'seleccion': 12000, 'confirmacion': 12500}
TARGET = 0.90


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def intermittent_skus():
    d = pd.read_csv(ROOT / 'training/datos_preparados/serie_diaria_sku.csv', parse_dates=['date'])
    d = d[d.date <= '2026-09-09']
    adi = d.groupby('sku').sales_qty.apply(lambda s: len(s) / max(1, int((s > 0).sum())))
    return sorted(adi[adi > ADI_LIMIT].index), {k: round(float(v), 3) for k, v in adi.items()}


# ---------------------------------------------------------------- parte A: método híbrido
def hybrid_task(args):
    s_index, scenario, rep, inter = args
    models, leads, cat, real, stock0 = f7.load_context()
    params = gen.calibrate(pd.read_csv(ROOT / 'training/datos_preparados/serie_diaria_sku.csv', parse_dates=['date']))
    syn = pd.DataFrame(gen.generate(params, scenario, rep, SEEDS['hibrido'] + 100 * s_index + rep),
                       columns=['scenario', 'replica', 'sku', 'date', 'sales_qty'])
    out = []
    for sku, g in syn.groupby('sku'):
        full = {**real[sku], **{date.fromisoformat(str(d)[:10]): float(v) for d, v in zip(g.date, g.sales_qty)}}
        L = int(leads[sku])
        for origin in ORIGINS:
            hist = {d: v for d, v in full.items() if d <= origin}
            actual = sum(full[origin + timedelta(days=i)] for i in range(1, L + 1))
            m28 = sum(f6.forecast(hist, sku, 'mean_28', None, origin, L))
            rf = m28 if sku in inter else sum(f6.forecast(hist, sku, 'random_forest', models['random_forest'], origin, L))
            out.append((scenario, rep, origin.isoformat(), sku, L, m28, rf, actual))
    return out


def run_hybrid(protocol):
    inter, _ = intermittent_skus()
    assert inter == protocol['parte_A_hibrido']['sku_intermitentes_esperados'], inter
    tasks = [(i, s, r, inter) for i, s in enumerate(gen.SCENARIOS) for r in range(30)]
    with Pool(min(32, len(tasks))) as pool:
        rows = [x for part in pool.map(hybrid_task, tasks) for x in part]
    w = pd.DataFrame(rows, columns=['scenario', 'replica', 'origin', 'sku', 'lead_days', 'mean_28', 'hibrido', 'actual'])
    w.to_csv(BASE / 'ventanas_hibrido.csv', index=False)
    rule = protocol['parte_A_hibrido']['regla']
    res = {}
    for scenario, g in w.groupby('scenario'):
        e28 = (g.mean_28 - g.actual).abs(); eh = (g.hibrido - g.actual).abs()
        diff = (eh.groupby(g.replica).mean() - e28.groupby(g.replica).mean()).to_numpy()
        res[scenario] = {'MAE_mean_28': float(e28.mean()), 'MAE_hibrido': float(eh.mean()),
                         'WAPE_hibrido': float(eh.sum() / g.actual.sum()),
                         'mejora_relativa': float(-diff.mean() / e28.groupby(g.replica).mean().mean()),
                         'IC95_diferencia': f6.bootstrap_ci(diff, 12999)}
    better = lambda s: res[s]['mejora_relativa'] >= rule['mejora_minima'] and res[s]['IC95_diferencia'][1] < 0
    cond = {'mejora_en_E1': better('E1_estable'),
            'mejora_en_E2_o_E3': better('E2_crecimiento') or better('E3_caida'),
            'sin_empeorar_mas_de_10': all(r['mejora_relativa'] >= -rule['empeoramiento_maximo'] for r in res.values()),
            'WAPE_E1_<=_20': res['E1_estable']['WAPE_hibrido'] <= 0.20}
    out = {'parte': 'A_hibrido', 'sku_intermitentes': inter, 'escenarios': res, 'condiciones': cond, 'apto': all(cond.values())}
    (BASE / 'resultado_hibrido.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    return out


# ---------------------------------------------------------------- parte B: políticas
def review_days(regime, seed, n):
    if regime == 'R3a5':
        rng = np.random.default_rng(seed + 50_000); days, t = [], -1
        while t < n:
            t += int(rng.integers(3, 6)); days.append(t)
        return [d for d in days if d < n]
    R = int(regime[1:])
    return [i for i in range(n) if (i + 1) % R == 0]


def policy_task(args):
    stage, s_index, scenario, rep = args
    models, leads, cat, real, stock0 = f7.load_context()
    params = gen.calibrate(pd.read_csv(ROOT / 'training/datos_preparados/serie_diaria_sku.csv', parse_dates=['date']))
    seed = SEEDS[stage] + 100 * s_index + rep
    demand = pd.DataFrame(gen.generate(params, scenario, rep, seed), columns=['scenario', 'replica', 'sku', 'date', 'sales_qty'])
    rows = []
    for sku, g in demand.groupby('sku'):
        dem = g.sales_qty.to_numpy(float); n = len(dem)
        L = leads[sku]; ss = float(cat.loc[sku, 'safety_stock'])
        for regime in REGIMES:
            rdays = review_days(regime, seed, n); rset = set(rdays); seq = [-1] + rdays
            nxt = {d: (seq[j + 1] - d if j + 1 < len(seq) else seq[j] - seq[j - 1]) for j, d in enumerate(seq)}
            for policy in POLICIES:
                for k in K_VALUES:
                    hist = dict(real[sku]); stock = stock0[sku]; arrivals = {}
                    m = dict(demand=0.0, sales=0.0, on_hand=0.0, orders=0, days=0)

                    def order(day, i, stock, pending):
                        cover = L + (nxt[i] if policy == 'B' else 0)
                        return f7.order_qty(f7.lead_forecast(hist, sku, 'mean_28', None, day, cover), k, ss, stock, pending)

                    q = order(f7.ORIGIN, -1, stock, 0.0)
                    if q > 0: arrivals[L - 1] = q
                    for i in range(n):
                        stock += arrivals.pop(i, 0)
                        sold = min(dem[i], stock); stock -= sold
                        day = f7.ORIGIN + timedelta(days=i + 1); hist[day] = sold; q = 0
                        if i in rset:
                            pending = float(sum(v for j, v in arrivals.items() if j > i))
                            q = order(day, i, stock, pending)
                            if q > 0: arrivals[i + L] = arrivals.get(i + L, 0) + q
                        if i >= f7.EVAL_FROM:
                            m['demand'] += dem[i]; m['sales'] += sold; m['on_hand'] += stock
                            m['orders'] += int(q > 0); m['days'] += 1
                    rows.append({'scenario': scenario, 'replica': rep, 'sku': sku, 'regime': regime,
                                 'policy': policy, 'k': k, **m})
    return rows


def per_sku_table(stage, cat):
    tasks = [(stage, i, s, r) for i, s in enumerate(gen.SCENARIOS) for r in range(20)]
    with Pool(min(32, len(tasks))) as pool:
        d = pd.DataFrame([x for part in pool.map(policy_task, tasks) for x in part])
    s = d.groupby(['policy', 'k', 'sku', 'scenario', 'regime']).agg(
        demand=('demand', 'sum'), sales=('sales', 'sum'), on_hand=('on_hand', 'sum'), days=('days', 'sum'),
        orders=('orders', 'sum')).reset_index()
    s['fill_rate'] = s.sales / s.demand
    s['inventory_value'] = s.on_hand / s.days * s.sku.map(cat.unit_cost)   # media por día y réplica
    s['orders'] = s.orders / 20
    s.to_csv(BASE / f'servicio_por_sku_{stage}.csv', index=False)
    return s


def config_eval(s, policy, kmap):
    """kmap: {sku: k}. Devuelve el servicio mínimo por SKU y el valor de inventario por escenario (media de regímenes)."""
    parts = [s[(s.policy == policy) & (s.sku == sku) & (s.k == k)] for sku, k in kmap.items()]
    x = pd.concat(parts)
    inv = x.groupby(['scenario', 'regime']).inventory_value.sum().groupby('scenario').mean()
    return {'servicio_min_sku': float(x.fill_rate.min()),
            'sku_bajo_objetivo': sorted(x.loc[x.fill_rate < TARGET, 'sku'].unique().tolist()),
            'valor_inventario_por_escenario': {k: float(v) for k, v in inv.items()},
            'valor_inventario_medio': float(inv.mean())}


def main():
    stage = sys.argv[1]
    started = time.time()
    protocol = json.loads((BASE / 'protocolo_fase10.json').read_text(encoding='utf-8'))
    for f, h in protocol['huellas'].items():
        assert sha(ROOT / f) == h, f'{f} distinto al congelado'
    ctx = f7.load_context(); cat = ctx[2]; skus = sorted(ctx[3])
    if stage == 'hibrido':
        out = run_hybrid(protocol)
    else:
        s = per_sku_table(stage, cat)
        if stage == 'seleccion':
            out = {'etapa': stage}
            for policy in POLICIES:
                ok = lambda q: (q.fill_rate >= TARGET).all()
                kg = [k for k in K_VALUES if ok(s[(s.policy == policy) & (s.k == k)])]
                ks = {sku: next((k for k in K_VALUES if ok(s[(s.policy == policy) & (s.k == k) & (s.sku == sku)])), None) for sku in skus}
                out[policy] = {'k_global': min(kg) if kg else None, 'k_por_sku': ks}
            (BASE / 'resultado_seleccion.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
        else:
            sel = json.loads((BASE / 'resultado_seleccion.json').read_text(encoding='utf-8'))
            out = {'etapa': stage, 'configuraciones': {}}
            for policy in POLICIES:
                kg, ks = sel[policy]['k_global'], sel[policy]['k_por_sku']
                g = config_eval(s, policy, {sku: kg for sku in skus}) if kg is not None else None
                p = config_eval(s, policy, ks) if None not in ks.values() else None
                out['configuraciones'][f'{policy}_global'] = g
                out['configuraciones'][f'{policy}_por_sku'] = p
                g_ok = g is not None and not g['sku_bajo_objetivo']
                p_ok = p is not None and not p['sku_bajo_objetivo']
                use_sku = p_ok and (not g_ok or p['valor_inventario_medio'] <= 0.95 * g['valor_inventario_medio'])
                out[f'decision_{policy}'] = ('por_sku' if use_sku else 'global' if g_ok else 'ninguna')
            (BASE / 'resultado_confirmacion.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf-8')
    out['python'] = platform.python_version(); out['segundos'] = round(time.time() - started, 1)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
