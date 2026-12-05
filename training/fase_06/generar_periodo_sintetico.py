"""Fase 6 · Generador del período sintético nuevo (10/10/2026 - 07/01/2027).

Ejecutar desde la raíz del proyecto: python training/fase_06/generar_periodo_sintetico.py

Calibración: solo días de diseño (entrenamiento + validación, hasta 09/09/2026). El test
original (10/09 - 09/10) no se usa para calibrar. Modelo por SKU, tipo "hurdle":
  - cada día hay venta con probabilidad p (proporción de días con venta, últimas 8 semanas);
  - si hay venta, cantidad = 1 + BinomialNegativa(media m-1, dispersión r), con
    m = nivel * factor_dia_semana * multiplicador_escenario / p.
El generador se fija en protocolo_fase06.json antes de ejecutar cualquier evaluación.
"""
import json, sys
from pathlib import Path
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
DESIGN_END = pd.Timestamp('2026-09-09')
LEVEL_DAYS = 56
START = pd.Timestamp('2026-10-10')
DAYS = 90
REPLICAS = 30
SCENARIOS = {
    'E1_estable': 'multiplicador 1',
    'E2_crecimiento': 'multiplicador lineal de 1,00 (día 1) a 1,25 (día 90)',
    'E3_caida': 'multiplicador 1 en días 1-30 y 0,70 desde el día 31',
}


def multiplier(scenario, day_index):
    """day_index empieza en 0 (10/10/2026)."""
    if scenario == 'E1_estable':
        return 1.0
    if scenario == 'E2_crecimiento':
        return 1.0 + 0.25 * day_index / (DAYS - 1)
    if scenario == 'E3_caida':
        return 1.0 if day_index < 30 else 0.70
    raise ValueError(scenario)


def calibrate(series):
    d = series.loc[series.date.le(DESIGN_END)].dropna(subset=['sales_qty'])
    params = {}
    for sku, g in d.groupby('sku'):
        x = g.sales_qty.to_numpy(float)
        dow = g.date.dt.dayofweek.to_numpy()
        overall = x.mean()
        factors = np.array([x[dow == k].mean() / overall for k in range(7)])
        factors = factors / factors.mean()
        recent = g.loc[g.date.gt(DESIGN_END - pd.Timedelta(days=LEVEL_DAYS))]
        level = float(recent.sales_qty.mean())
        p = float((recent.sales_qty > 0).mean())
        pos = x > 0
        adj = x[pos] / factors[dow[pos]]          # cantidades positivas sin efecto semanal
        mu1 = adj.mean() - 1.0                     # media de la parte negativa-binomial
        excess = adj.var(ddof=0) - mu1
        r = float(mu1 ** 2 / excess) if excess > 1e-9 and mu1 > 0 else 1e6  # 1e6 ~ Poisson
        params[sku] = {'level': level, 'p_sale': p, 'dow_factors': factors.tolist(), 'nb_r': r}
    return params


def generate(params, scenario, replica, seed):
    rng = np.random.default_rng(seed)
    rows = []
    for sku in sorted(params):
        q = params[sku]
        for i in range(DAYS):
            day = START + pd.Timedelta(days=i)
            if rng.random() >= q['p_sale']:
                qty = 0
            else:
                m = q['level'] * q['dow_factors'][day.dayofweek] * multiplier(scenario, i) / q['p_sale']
                mu1 = max(m - 1.0, 1e-9)
                r = q['nb_r']
                qty = 1 + int(rng.negative_binomial(r, r / (r + mu1)))
            rows.append((scenario, replica, sku, day.strftime('%Y-%m-%d'), qty))
    return rows


def seed_for(s_index, replica):
    return 6000 + 100 * s_index + replica


def main():
    series = pd.read_csv(ROOT / 'training/datos_preparados/serie_diaria_sku.csv', parse_dates=['date'])
    params = calibrate(series)
    rows = []
    for s_index, scenario in enumerate(SCENARIOS):
        for replica in range(REPLICAS):
            rows += generate(params, scenario, replica, seed_for(s_index, replica))
    out = pd.DataFrame(rows, columns=['scenario', 'replica', 'sku', 'date', 'sales_qty'])
    out.to_csv(BASE / 'periodo_sintetico.csv', index=False)
    (BASE / 'parametros_generador.json').write_text(json.dumps(params, indent=2), encoding='utf-8')
    print(f'Filas generadas: {len(out)} ({len(SCENARIOS)} escenarios x {REPLICAS} réplicas x 12 SKU x {DAYS} días)')


if __name__ == '__main__':
    sys.exit(main())
