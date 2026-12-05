"""Fase 6 · Evaluación en el período sintético nuevo, según protocolo_fase06.json.

Ejecutar desde la raíz del proyecto, después del generador:
    python training/fase_06/evaluar_fase06.py

Solo inferencia con los modelos activos de models/ (ajustados hasta 10/08/2026); no reentrena.
Antes de evaluar verifica: huellas SHA-256 del protocolo, paridad con Store.forecast de la app
y reproducibilidad del período sintético (se regenera y se compara).
"""
import json, hashlib, shutil, sys, tempfile, time, platform
from pathlib import Path
from datetime import date, timedelta
import numpy as np
import pandas as pd

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
sys.path[:0] = [str(ROOT), str(BASE)]
import core
import generar_periodo_sintetico as gen

MODELS = ['mean_28', 'ridge', 'decision_tree', 'random_forest']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def forecast(history, sku, model_name, model, origin, horizon=30):
    """Mismo algoritmo que core.Store.forecast, sin SQLite. history: {date: ventas} hasta origin."""
    h = dict(history)
    mean = float(np.mean([h[origin - timedelta(days=i)] for i in range(28)]))
    out = []
    for i in range(1, horizon + 1):
        day = origin + timedelta(days=i)
        qty = mean if model_name == 'mean_28' else core.predict(model, core.features(sku, h, day))
        h[day] = qty
        out.append(qty)
    return out


def check_parity(real, models):
    tmp = Path(tempfile.mkdtemp())
    try:
        for d in ['data', 'models']:
            shutil.copytree(ROOT / d, tmp / d)
        store = core.Store(tmp)
        origin = date(2026, 10, 9)
        for name in MODELS:
            for sku in sorted(real):
                app = [x['units'] for x in store.forecast(sku, name)['days']]
                mine = forecast(real[sku], sku, name, models.get(name), origin)
                assert np.allclose(app, mine, rtol=0, atol=1e-12), (name, sku)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def bootstrap_ci(values, seed, n=2000):
    rng = np.random.default_rng(seed)
    v = np.asarray(values, float)
    means = v[rng.integers(0, len(v), (n, len(v)))].mean(axis=1)
    return [float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))]


def main():
    started = time.time()
    protocol = json.loads((BASE / 'protocolo_fase06.json').read_text(encoding='utf-8'))
    assert sha(BASE / 'generar_periodo_sintetico.py') == protocol['huellas']['generar_periodo_sintetico.py'], 'Generador distinto al congelado'
    assert sha(BASE / 'evaluar_fase06.py') == protocol['huellas']['evaluar_fase06.py'], 'Evaluador distinto al congelado'
    for name in MODELS[1:]:
        assert sha(ROOT / f'models/{name}.json') == protocol['huellas'][f'models/{name}.json'], f'Modelo {name} cambió'

    models = {n: json.loads((ROOT / f'models/{n}.json').read_text(encoding='utf-8')) for n in MODELS[1:]}
    leads = json.loads((ROOT / 'data/lead_times.json').read_text())
    safety = pd.read_csv(ROOT / 'data/catalogo_parametros.csv').set_index('sku').safety_stock.astype(float).to_dict()
    raw = pd.read_csv(ROOT / 'data/serie_diaria_sku.csv').dropna(subset=['sales_qty'])
    real = {s: {date.fromisoformat(d): float(v) for d, v in zip(g.date, g.sales_qty)} for s, g in raw.groupby('sku')}
    assert all(max(h) == date(2026, 10, 9) for h in real.values())
    check_parity(real, models)

    # Reproducibilidad: el período se regenera en memoria y debe coincidir con el CSV guardado.
    synth = pd.read_csv(BASE / 'periodo_sintetico.csv')
    params = gen.calibrate(pd.read_csv(ROOT / 'training/datos_preparados/serie_diaria_sku.csv', parse_dates=['date']))
    regen = []
    for s_index, scenario in enumerate(gen.SCENARIOS):
        for rep in range(gen.REPLICAS):
            regen += gen.generate(params, scenario, rep, gen.seed_for(s_index, rep))
    regen = pd.DataFrame(regen, columns=synth.columns)
    assert regen.equals(synth), 'El período sintético no es reproducible'

    origins = [date.fromisoformat(o) for o in protocol['origenes']]
    windows = []
    daily = {}  # (escenario, modelo) -> [suma |e|, suma e^2, n]
    for (scenario, rep, sku), g in synth.groupby(['scenario', 'replica', 'sku'], sort=True):
        future = {date.fromisoformat(d): float(v) for d, v in zip(g.date, g.sales_qty)}
        full = {**real[sku], **future}
        for origin in origins:
            hist = {d: v for d, v in full.items() if d <= origin}
            actual = [full[origin + timedelta(days=i)] for i in range(1, 31)]
            L = int(leads[sku])
            for name in MODELS:
                pred = forecast(hist, sku, name, models.get(name), origin)
                e = np.array(pred) - np.array(actual)
                acc = daily.setdefault((scenario, name), [0.0, 0.0, 0])
                acc[0] += float(np.abs(e).sum()); acc[1] += float((e * e).sum()); acc[2] += len(e)
                windows.append((scenario, int(rep), origin.isoformat(), sku, name, L,
                                float(sum(pred[:L])), float(sum(actual[:L]))))

    w = pd.DataFrame(windows, columns=['scenario', 'replica', 'origin', 'sku', 'model', 'lead_days', 'pred_lead', 'actual_lead'])
    w['error'] = w.pred_lead - w.actual_lead
    w['safety_stock'] = w.sku.map(safety)
    w['under_beyond_safety'] = (w.actual_lead - w.pred_lead) > w.safety_stock
    w.to_csv(BASE / 'ventanas_plazo.csv', index=False)

    tol = protocol['tolerancias']
    rule = protocol['regla_decision']
    summary = {'escenarios': {}}
    for scenario, ws in w.groupby('scenario'):
        res = {}
        base_rep = ws[ws.model == 'mean_28'].groupby('replica').error.apply(lambda e: e.abs().mean())
        for name, wm in ws.groupby('model'):
            sku_rmse = wm.groupby('sku').error.apply(lambda e: float(np.sqrt((e ** 2).mean())))
            limit = {s: safety[s] / tol['z_servicio'] for s in sku_rmse.index}
            a = daily[(scenario, name)]
            r = {'MAE_plazo': float(wm.error.abs().mean()),
                 'WAPE_plazo': float(wm.error.abs().sum() / wm.actual_lead.sum()),
                 'sesgo_plazo': float(wm.error.mean()),
                 'MAE_diario': a[0] / a[2], 'RMSE_diario': float(np.sqrt(a[1] / a[2])),
                 'tasa_subestimacion_mayor_stock_seguridad': float(wm.under_beyond_safety.mean()),
                 'sku_rmse_sobre_limite': [s for s in sku_rmse.index if sku_rmse[s] > limit[s]],
                 'ventanas': int(len(wm))}
            r['cumple_tolerancia'] = bool(r['WAPE_plazo'] <= tol['WAPE_plazo_max'] and not r['sku_rmse_sobre_limite'])
            if name != 'mean_28':
                rep = wm.groupby('replica').error.apply(lambda e: e.abs().mean())
                diff = (rep - base_rep).to_numpy()
                r['diferencia_MAE_vs_mean_28'] = float(diff.mean())
                r['IC95_diferencia'] = bootstrap_ci(diff, protocol['semilla_bootstrap'])
                r['mejora_relativa'] = float(-diff.mean() / base_rep.mean())
            res[name] = r
        summary['escenarios'][scenario] = res

    def better(name, scenario):
        r = summary['escenarios'][scenario][name]
        return r['mejora_relativa'] >= rule['mejora_minima'] and r['IC95_diferencia'][1] < 0

    decision = {}
    for name in MODELS[1:]:
        others = [s for s in summary['escenarios'] if s != rule['escenario_principal']]
        cond = {
            'mejora_en_principal': better(name, rule['escenario_principal']),
            'mejora_en_otro_escenario': any(better(name, s) for s in others),
            'sin_empeorar_mas_del_limite': all(summary['escenarios'][s][name]['mejora_relativa'] >= -rule['empeoramiento_maximo'] for s in summary['escenarios']),
            'tolerancia_en_principal': summary['escenarios'][rule['escenario_principal']][name]['cumple_tolerancia'],
        }
        decision[name] = {'condiciones': cond, 'apto': all(cond.values())}
    aptos = [n for n in decision if decision[n]['apto']]
    chosen = max(aptos, key=lambda n: summary['escenarios'][rule['escenario_principal']][n]['mejora_relativa']) if aptos else 'mean_28'
    summary.update({'decision_por_modelo': decision, 'metodo_recomendado_para_reposicion': chosen,
                    'alcance_de_la_decision': 'entorno sintético de la fase 6; no promueve modelos ni cambia la app',
                    'periodo_sintetico_sha256': sha(BASE / 'periodo_sintetico.csv'),
                    'paridad_con_app': True, 'periodo_reproducible': True,
                    'python': platform.python_version(), 'numpy': np.__version__, 'pandas': pd.__version__,
                    'segundos': round(time.time() - started, 1)})
    (BASE / 'resultados_fase06.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
