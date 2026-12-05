"""Compara el entrenamiento reproducido (corte 3) con los modelos activos de models/ y las métricas publicadas."""
import json,hashlib,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];OUT=HERE/'experimento_03'
res={'fecha':'2026-12-05','comando':'python entrenar_experimento_03.py (en esta carpeta)','entorno':{'python':sys.version.split()[0],'numpy':np.__version__}}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
for k in ['decision_tree','random_forest']:
    a=json.loads((ROOT/f'models/{k}.json').read_text(encoding='utf-8'));b=json.loads((OUT/f'{k}_fold_3.json').read_text(encoding='utf-8'))
    res[k]={'arboles_identicos':a['trees']==b['trees'],'variables_identicas':a['features']==b['features'] and a['skus']==b['skus'],'n_arboles':len(b['trees']),
            'sha256_activo':sha(ROOT/f'models/{k}.json'),'sha256_reproducido':sha(OUT/f'{k}_fold_3.json')}
s=json.loads((OUT/'resumen.json').read_text(encoding='utf-8'));pub=json.loads((ROOT/'data/metrics.json').read_text(encoding='utf-8'))
mine={r['model']:r for r in s['main_daily']}
res['metricas_diarias']={r['model']:{'MAE_publicado':r['MAE'],'MAE_reproducido':mine[r['model']]['MAE'],'RMSE_publicado':r['RMSE'],'RMSE_reproducido':mine[r['model']]['RMSE'],
    'coinciden':abs(r['MAE']-mine[r['model']]['MAE'])<1e-9 and abs(r['RMSE']-mine[r['model']]['RMSE'])<1e-9} for r in pub['main_daily']}
res['mae_en_plazo']={m:{'publicado':pub['lead_MAE'][m],'reproducido':s['lead_MAE'][m],'coinciden':abs(pub['lead_MAE'][m]-s['lead_MAE'][m])<1e-9} for m in pub['lead_MAE']}
res['ridge_coincide_con_modelo_previo']=s['ridge_matches_prior_model']
res['todo_coincide']=all(res[k]['arboles_identicos'] and res[k]['variables_identicas'] for k in ['decision_tree','random_forest']) and all(v['coinciden'] for v in res['metricas_diarias'].values()) and all(v['coinciden'] for v in res['mae_en_plazo'].values()) and res['ridge_coincide_con_modelo_previo']
(HERE/'resultado_comparacion.json').write_text(json.dumps(res,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in res.items() if k not in('entorno',)},ensure_ascii=False,indent=1))
