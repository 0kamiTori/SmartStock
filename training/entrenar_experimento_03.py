"""CART y Random Forest en NumPy. Validacion retrospectiva; nunca lee test.csv.
Ejecutar desde cualquier carpeta: python entrenar_experimento_03.py
Requiere numpy y pandas. Los modelos son JSON, sin pickle ni dependencias ML.
"""
from pathlib import Path
import json, hashlib, platform, time
import numpy as np
import pandas as pd
from entrenar_primer_modelo import RidgeVentas, recursive_forecast

BASE=Path(__file__).resolve().parent
OUT=BASE/'experimento_03'
OUT.mkdir(exist_ok=True)

class Tree:
    def __init__(self, depth=5, leaf=10, max_features=None, seed=42):
        self.depth,self.leaf,self.max_features,self.seed=depth,leaf,max_features,seed
    def fit(self,x,y):
        self.rng=np.random.default_rng(self.seed)
        self.root=self._grow(np.asarray(x,float),np.asarray(y,float),0)
        return self
    def _grow(self,x,y,depth):
        n=len(y); node={'value':float(y.mean()),'n':n}
        if depth>=self.depth or n<2*self.leaf or np.var(y)<1e-12:return node
        features=np.arange(x.shape[1]) if self.max_features is None else self.rng.choice(x.shape[1],self.max_features,replace=False)
        total=y.sum(); best=float(np.sum((y-y.mean())**2)); split=None
        for j in features:
            ix=np.argsort(x[:,j],kind='stable'); xx=x[ix,j]; yy=y[ix]
            k=np.arange(self.leaf,n-self.leaf+1)
            k=k[xx[k-1]<xx[k]]
            if not len(k):continue
            cs=np.cumsum(yy); cq=np.cumsum(yy*yy)
            err=cq[k-1]-cs[k-1]**2/k+(cq[-1]-cq[k-1])-(total-cs[k-1])**2/(n-k)
            h=int(np.argmin(err))
            if err[h]<best-1e-10:
                best=float(err[h]); kk=int(k[h]); split=(int(j),float(xx[kk-1]+(xx[kk]-xx[kk-1])/2))
        if split is None:return node
        j,t=split; mask=x[:,j]<=t
        assert mask.sum()>=self.leaf and (~mask).sum()>=self.leaf
        node.update(feature=j,threshold=t,left=self._grow(x[mask],y[mask],depth+1),right=self._grow(x[~mask],y[~mask],depth+1))
        return node
    def predict(self,x):
        def one(row):
            node=self.root
            while 'feature' in node:node=node['left'] if row[node['feature']]<=node['threshold'] else node['right']
            return node['value']
        return np.array([one(row) for row in np.asarray(x,float)])

class Model:
    def __init__(self,kind,features):self.kind,self.features=kind,list(features)
    def matrix(self,frame):
        unknown=set(frame.sku.astype(str))-set(self.skus)
        if unknown:raise ValueError('Unknown SKU')
        x=frame[self.features].to_numpy(float)
        if not np.isfinite(x).all():raise ValueError('Nonfinite predictors')
        return np.column_stack([x,*[(frame.sku.astype(str)==s).to_numpy(float) for s in self.skus]])
    def fit(self,frame,y):
        self.skus=sorted(frame.sku.astype(str).unique());x=self.matrix(frame);y=np.asarray(y,float)
        rng=np.random.default_rng(42);self.trees=[]
        for k in range(80 if self.kind=='random_forest' else 1):
            ix=rng.integers(0,len(y),len(y)) if self.kind=='random_forest' else np.arange(len(y))
            t=Tree(depth=7 if self.kind=='random_forest' else 5,leaf=8 if self.kind=='random_forest' else 10,max_features=4 if self.kind=='random_forest' else None,seed=42+k)
            self.trees.append(t.fit(x[ix],y[ix]))
        return self
    def predict(self,frame):
        x=self.matrix(frame)
        return np.maximum(0,np.mean([t.predict(x) for t in self.trees],axis=0))
    def save(self,path):
        path.write_text(json.dumps({'implementation':'NumPy CART squared-error, not sklearn','kind':self.kind,'features':self.features,'skus':self.skus,'trees':[t.root for t in self.trees]},ensure_ascii=False),encoding='utf-8')
    @classmethod
    def load(cls,path):
        d=json.loads(path.read_text(encoding='utf-8'));m=cls(d['kind'],d['features']);m.skus=d['skus'];m.trees=[]
        for root in d['trees']:
            t=Tree();t.root=root;m.trees.append(t)
        return m

def score(model,protocol,pred,actual,fold):
    e=np.asarray(pred)-np.asarray(actual)
    return {'model':model,'protocol':protocol,'fold':fold,'n':len(e),'MAE':float(np.abs(e).mean()),'RMSE':float(np.sqrt((e*e).mean())),'bias':float(e.mean())}

def run():
    # Tests de la implementacion antes de entrenar sobre datos del proyecto.
    x=np.array([[0],[0],[1],[1]],float);y=np.array([2,2,8,8],float)
    assert np.allclose(Tree(depth=1,leaf=2).fit(x,y).predict(x),y)
    assert np.allclose(Tree(depth=0,leaf=1).fit(x,y).predict(x),5)
    data=BASE/'datos_preparados';config=json.loads((data/'config_modelado.json').read_text(encoding='utf-8'))
    train=pd.read_csv(data/'train.csv',parse_dates=['target_date','feature_cutoff_date'])
    valid=pd.read_csv(data/'validation.csv',parse_dates=['target_date','feature_cutoff_date'])
    assert len(train)==735 and len(valid)==360 and train.target_date.max()<valid.target_date.min()
    assert (train.feature_cutoff_date<train.target_date).all() and (valid.feature_cutoff_date<valid.target_date).all()
    # Se filtra hasta validacion antes de crear o puntuar pronosticos.
    series=pd.read_csv(data/'serie_diaria_sku.csv',parse_dates=['date'])
    series=series.loc[series.date.le(valid.target_date.max())].copy()
    allrows=pd.concat([train,valid],ignore_index=True)
    folds=pd.read_csv(data/'cortes_backtesting.csv')
    params={'decision_tree':{'depth':5,'leaf':10,'features_per_split':24},'random_forest':{'trees':80,'depth':7,'leaf':8,'features_per_split':4,'bootstrap':True,'seed':42}}
    plan={'experiment':'03','status':'retrospective validation extension after original test consumed','parameters':params,'hyperparameter_search':False,'new_test_evaluated':False,'target':'recorded sales forecasting','folds':folds.to_dict('records'),'implementation':'own NumPy CART and Random Forest; not scikit-learn','main_train_rows':735,'main_validation_rows':360}
    (OUT/'protocolo_antes_de_entrenar.json').write_text(json.dumps(plan,indent=2),encoding='utf-8')
    started=time.time();metrics=[];predictions=[];leads=[]
    suppliers=pd.read_csv(data/'proveedores_parametros.csv')
    catalog=pd.read_csv(data/'catalogo_parametros.csv')
    # Parametros por SKU tomados del protocolo anterior, sin leer resultados de test.
    leadmap=json.loads((BASE/'fase_05'/'protocolo_congelado.json').read_text(encoding='utf-8'))['lead_time_days_by_sku']
    for fold in folds.to_dict('records'):
        f=int(fold['fold']);origin=pd.Timestamp(fold['forecast_origin']);end=pd.Timestamp(fold['validation_end'])
        tr=allrows.loc[allrows.target_date.le(origin)].copy();va=allrows.loc[allrows.target_date.gt(origin)&allrows.target_date.le(end)].copy()
        assert len(va)==360 and tr.target_date.max()<va.target_date.min()
        models={k:Model(k,config['numeric_features']).fit(tr,tr.target_sales_qty) for k in params}
        models['ridge']=RidgeVentas(config['numeric_features'],10).fit(tr,tr.target_sales_qty)
        for name,m in models.items():
            if name in params:
                path=OUT/f'{name}_fold_{f}.json';m.save(path)
                assert np.allclose(m.predict(va),Model.load(path).predict(va))
            elif f==3:
                prev=RidgeVentas.from_dict(json.loads((BASE/'experimento_01'/'modelo_ridge_ventas.json').read_text(encoding='utf-8')))
                assert np.allclose(m.predict(va),prev.predict(va))
            metrics.append(score(name,'training_diagnostic',m.predict(tr),tr.target_sales_qty,f))
            p=va[['sku','target_date','target_sales_qty']].copy();p['prediction']=m.predict(va);p['protocol']='daily_one_step';p['model']=name;p['fold']=f;predictions.append(p)
            rec=recursive_forecast(m,series.loc[series.date.le(origin)],origin,30).rename(columns={'predicted_sales_qty':'prediction'})
            rec=rec.merge(va[['sku','target_date','target_sales_qty']],on=['sku','target_date'],validate='one_to_one');rec['protocol']='fixed_origin_30_days';rec['model']=name;rec['fold']=f;predictions.append(rec[p.columns])
        p=va[['sku','target_date','target_sales_qty']].copy();p['prediction']=va.sales_mean_28;p['protocol']='daily_one_step';p['model']='mean_28';p['fold']=f;predictions.append(p)
        p=p.copy();past=series.loc[series.date.le(origin)].sort_values('date').groupby('sku').tail(28).groupby('sku').sales_qty.mean();p['prediction']=p.sku.map(past);p['protocol']='fixed_origin_30_days';predictions.append(p)
    preds=pd.concat(predictions,ignore_index=True)
    for (f,name,protocol),p in preds.groupby(['fold','model','protocol']):
        metrics.append(score(name,protocol,p.prediction,p.target_sales_qty,int(f)))
        if protocol=='fixed_origin_30_days':
            for sku,g in p.groupby('sku'):
                g=g.sort_values('target_date').iloc[:leadmap[sku]]
                leads.append({'fold':int(f),'model':name,'sku':sku,'lead_days':leadmap[sku],'actual_total':float(g.target_sales_qty.sum()),'predicted_total':float(g.prediction.sum()),'absolute_error':float(abs(g.prediction.sum()-g.target_sales_qty.sum()))})
    met=pd.DataFrame(metrics);ld=pd.DataFrame(leads)
    preds.to_csv(OUT/'predicciones_validacion.csv',index=False)
    met.to_csv(OUT/'metricas_por_corte.csv',index=False)
    ld.to_csv(OUT/'errores_plazo_por_sku.csv',index=False)
    ag=[]
    for (name,protocol),p in preds.groupby(['model','protocol']):ag.append(score(name,protocol,p.prediction,p.target_sales_qty,'ALL'))
    pd.DataFrame(ag).to_csv(OUT/'metricas_agregadas.csv',index=False)
    summary={'plan':plan,'seconds':time.time()-started,'numpy':np.__version__,'pandas':pd.__version__,'python':platform.python_version(),'main_daily':met.loc[(met.fold==3)&met.protocol.eq('daily_one_step')].to_dict('records'),'all_daily':[r for r in ag if r['protocol']=='daily_one_step'],'lead_MAE':ld.groupby('model').absolute_error.mean().to_dict(),'leakage_checks_passed':True,'serialization_roundtrip_passed':True,'algorithm_sanity_checks_passed':True,'ridge_matches_prior_model':True,'unique_validation_sku_days':int(preds[['sku','target_date']].drop_duplicates().shape[0]),'test_reused':False}
    (OUT/'resumen.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'requirements.txt').write_text(f'numpy=={np.__version__}\npandas=={pd.__version__}\n',encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':run()
