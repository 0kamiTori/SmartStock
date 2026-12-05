"""Datos SINTÉTICOS de demostración para la sustentación (no son ventas reales).

Ejecutar desde la raíz:  python training/demo/generar_datos_demo.py

Continúa la serie del 09/10/2026 hasta el 03/12/2026 (55 días) para los 12 SKU:
  * demanda: generador calibrado de la fase 6, escenario estable, semilla 11000 + réplica 0;
  * existencias: se simula la política vigente de la app 0.1.2 (mean_28, 1,25 × stock de seguridad,
    pedidos cada 3-5 días al azar, llegada el día del plazo, ventas perdidas si no hay stock).
Salidas en data/demo/:
  * ventas_sinteticas_2026-10-10_a_2026-12-03.csv  -> formato de importación de la app;
  * detalle_simulacion_demo.csv -> demanda sin censurar, pedidos y recepciones (para explicar).
"""
import sys, math
from pathlib import Path
from datetime import timedelta
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / 'training' / 'fase_07')]
import core
import simular_politica as f7
gen = f7.gen

SEED = 11000
DAYS = 55            # 10/10/2026 a 03/12/2026
K = core.SAFETY_MULTIPLIER
OUT = ROOT / 'data' / 'demo'


def main():
    models, leads, cat, real, stock0 = f7.load_context()
    params = gen.calibrate(pd.read_csv(ROOT / 'training/datos_preparados/serie_diaria_sku.csv', parse_dates=['date']))
    dem = pd.DataFrame(gen.generate(params, 'E1_estable', 0, SEED), columns=['scenario', 'replica', 'sku', 'date', 'sales_qty'])
    rng = np.random.default_rng(SEED + 1)
    reviews, t = set(), -1
    while t < DAYS:
        t += int(rng.integers(3, 6)); reviews.add(t)   # mismo calendario de pedidos para todos los SKU
    imp, det = [], []
    for sku, g in dem.groupby('sku'):
        d = g.sales_qty.to_numpy(float)[:DAYS]
        L = leads[sku]; ss = float(cat.loc[sku, 'safety_stock'])
        hist = dict(real[sku]); stock = stock0[sku]; arrivals = {}
        q = f7.order_qty(f7.lead_forecast(hist, sku, 'mean_28', None, f7.ORIGIN, L), K, ss, stock, 0.0)
        if q > 0: arrivals[L - 1] = q
        for i in range(DAYS):
            received = arrivals.pop(i, 0); stock += received
            sold = min(d[i], stock); stock -= sold
            day = f7.ORIGIN + timedelta(days=i + 1); hist[day] = sold
            q = 0
            if i in reviews:
                pending = float(sum(v for j, v in arrivals.items() if j > i))
                q = f7.order_qty(f7.lead_forecast(hist, sku, 'mean_28', None, day, L), K, ss, stock, pending)
                if q > 0: arrivals[i + L] = arrivals.get(i + L, 0) + q
            imp.append({'sku': sku, 'date': day.isoformat(), 'sales_qty': int(sold), 'ending_stock_balance': int(stock)})
            det.append({'sku': sku, 'date': day.isoformat(), 'demanda_sin_censurar': int(d[i]), 'vendido': int(sold),
                        'perdido': int(d[i] - sold), 'recibido': int(received), 'pedido_emitido': int(q),
                        'stock_cierre': int(stock)})
    OUT.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(imp).sort_values(['sku', 'date']).to_csv(OUT / 'ventas_sinteticas_2026-10-10_a_2026-12-03.csv', index=False)
    det = pd.DataFrame(det).sort_values(['sku', 'date'])
    det.to_csv(OUT / 'detalle_simulacion_demo.csv', index=False)
    s = det.groupby('sku')[['demanda_sin_censurar', 'vendido', 'perdido']].sum()
    s['servicio'] = (s.vendido / s.demanda_sin_censurar).round(3)
    print(s.to_string()); print('servicio global', round(s.vendido.sum() / s.demanda_sin_censurar.sum(), 3))


if __name__ == '__main__':
    main()
