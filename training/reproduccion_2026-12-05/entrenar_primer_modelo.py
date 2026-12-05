"""Primer candidato SmartStock AI: regresión Ridge implementada con NumPy.
Solo ajusta con train y compara con referencias en validation. No lee test.csv.
Ejecutar: python entrenar_primer_modelo.py
"""
from __future__ import annotations
import hashlib,json
from pathlib import Path
import numpy as np
import pandas as pd

class RidgeVentas:
    """Escala numéricas con train, codifica SKU y resuelve mínimos cuadrados L2."""
    def __init__(self,numeric_features,alpha=10.0):
        if alpha<=0:raise ValueError("alpha debe ser positiva")
        self.numeric_features=list(numeric_features)
        self.alpha=float(alpha)
    def _matrix(self,frame):
        unknown=set(frame.sku.astype(str))-set(self.sku_levels)
        if unknown:raise ValueError(f"SKU sin historial de entrenamiento: {sorted(unknown)}")
        values=frame[self.numeric_features].to_numpy(dtype=float)
        if not np.isfinite(values).all():raise ValueError("Entradas numéricas incompletas")
        numeric=(values-self.mean)/self.scale
        categorical=np.column_stack([(frame.sku.astype(str)==sku).to_numpy(dtype=float) for sku in self.sku_levels])
        return np.column_stack([numeric,categorical])
    def fit(self,frame,y):
        values=frame[self.numeric_features].to_numpy(dtype=float)
        y=np.asarray(y,dtype=float)
        if not np.isfinite(values).all() or not np.isfinite(y).all():raise ValueError("Datos de ajuste incompletos")
        self.mean=values.mean(axis=0)
        scale=values.std(axis=0,ddof=0)
        self.scale=np.where(scale>0,scale,1.0)
        self.sku_levels=sorted(frame.sku.astype(str).unique())
        x=self._matrix(frame)
        xmean=x.mean(axis=0)
        ymean=y.mean()
        centered=x-xmean
        # Matriz aumentada: ||y-Xw||² + alpha*||w||²; intercepto sin penalizar.
        augmented=np.vstack([centered,np.sqrt(self.alpha)*np.eye(x.shape[1])])
        target=np.concatenate([y-ymean,np.zeros(x.shape[1])])
        self.coef=np.linalg.lstsq(augmented,target,rcond=None)[0]
        self.intercept=float(ymean-xmean@self.coef)
        return self
    def predict_raw(self,frame):
        return self.intercept+self._matrix(frame)@self.coef
    def predict(self,frame):
        return np.maximum(0.0,self.predict_raw(frame))
    def to_dict(self):
        return {"model_type":"RidgeVentas_numpy","model_version":"1.0","alpha":self.alpha,
          "numeric_features":self.numeric_features,"sku_levels":self.sku_levels,
          "numeric_mean":self.mean.tolist(),"numeric_scale":self.scale.tolist(),
          "coef":self.coef.tolist(),"intercept":self.intercept,
          "output_rule":"max(0, raw_prediction); not rounded; point forecasts",
          "unseen_sku_rule":"raise ValueError"}
    @classmethod
    def from_dict(cls,value):
        result=cls(value["numeric_features"],value["alpha"])
        result.sku_levels=value["sku_levels"]
        result.mean=np.asarray(value["numeric_mean"])
        result.scale=np.asarray(value["numeric_scale"])
        result.coef=np.asarray(value["coef"])
        result.intercept=float(value["intercept"])
        return result

def make_features(sku,history,target_date):
    """history solo contiene ventas conocidas o predicciones ya emitidas."""
    target_date=pd.Timestamp(target_date).normalize()
    history=history.sort_index()
    if not history.index.max()<target_date:raise ValueError("La historia contiene el día objetivo o futuro")
    expected=pd.date_range(target_date-pd.Timedelta(days=28),target_date-pd.Timedelta(days=1))
    if not expected.isin(history.index).all():raise ValueError("Historia diaria incompleta")
    tail=history.reindex(expected)
    if tail.isna().any():raise ValueError("Menos de 28 días conocidos")
    positive_dates=history.index[history.gt(0)]
    if not len(positive_dates):raise ValueError("No hay venta previa conocida")
    row={"sku":sku,"target_day_of_week":target_date.dayofweek,"target_month":target_date.month,
      "target_is_weekend":int(target_date.dayofweek>=5),"sales_mean_7":float(tail.iloc[-7:].mean()),
      "sales_mean_28":float(tail.mean()),"sales_std_14":float(tail.iloc[-14:].std(ddof=0)),
      "sales_nonzero_rate_28":float(tail.gt(0).mean()),
      "days_since_last_sale":int((target_date-positive_dates[-1]).days)}
    for lag in [1,7,14,28]:row[f"sales_lag_{lag}"]=float(history.loc[target_date-pd.Timedelta(days=lag)])
    return pd.DataFrame([row])

def recursive_forecast(model,series,origin,horizon=30):
    origin=pd.Timestamp(origin).normalize()
    # Se descarta el futuro antes de construir cualquier variable.
    past=series.loc[series.date.le(origin),["sku","date","sales_qty"]].copy()
    rows=[]
    for sku,part in past.groupby("sku"):
        history=part.set_index("date").sales_qty.sort_index().dropna()
        for h in range(1,horizon+1):
            date=origin+pd.Timedelta(days=h)
            x=make_features(sku,history,date)
            pred=float(model.predict(x)[0])
            rows.append({"sku":sku,"target_date":date,"forecast_origin":origin,
              "horizon_day":h,"predicted_sales_qty":pred})
            history.loc[date]=pred
    return pd.DataFrame(rows)

def summarize(predictions):
    rows=[]
    for (protocol,model),part in predictions.groupby(["protocol","model"]):
        groups=[("ALL",part),*list(part.groupby("sku"))]
        for sku,group in groups:
            error=group.predicted_sales_qty.to_numpy()-group.actual_sales_qty.to_numpy()
            rows.append({"protocol":protocol,"model":model,"sku":sku,"n":len(group),
              "MAE":float(np.mean(abs(error))),"RMSE":float(np.sqrt(np.mean(error**2))),
              "bias_prediction_minus_actual":float(np.mean(error))})
    return pd.DataFrame(rows)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def run(base):
    alpha=10.0
    base=Path(base)
    data=base/"datos_preparados"
    output=base/"experimento_01";output.mkdir(exist_ok=True)
    config=json.loads((data/"config_modelado.json").read_text(encoding="utf-8"))
    train=pd.read_csv(data/"train.csv",parse_dates=["target_date","feature_cutoff_date"])
    valid=pd.read_csv(data/"validation.csv",parse_dates=["target_date","feature_cutoff_date"])
    origin=train.target_date.max()
    assert origin<valid.target_date.min()
    assert train.partition.eq("train").all() and valid.partition.eq("validation").all()
    x=train[config["features"]]; y=train[config["target"]]
    model=RidgeVentas(config["numeric_features"],alpha).fit(x,y)
    # Registro del entrenamiento. No se ajusta alpha con validation.
    model_dict=model.to_dict()
    model_dict["training"]={"rows":len(train),"target_start":str(train.target_date.min().date()),
      "target_end":str(origin.date()),"train_csv_sha256":sha(data/"train.csv"),
      "config_sha256":sha(data/"config_modelado.json"),
      "alpha_policy":"10 predeclared for first candidate; no hyperparameter search",
      "fit_data":"train only; numeric means/scales and SKU levels fitted on train only"}
    (output/"modelo_ridge_ventas.json").write_text(json.dumps(model_dict,ensure_ascii=False,indent=2),encoding="utf-8")
    roundtrip=RidgeVentas.from_dict(json.loads((output/"modelo_ridge_ventas.json").read_text(encoding="utf-8")))
    assert np.allclose(model.predict(valid),roundtrip.predict(valid))
    daily_predictions=valid[["sku","target_date"]].copy()
    daily_predictions["actual_sales_qty"]=valid.target_sales_qty
    daily_predictions["predicted_sales_qty"]=model.predict(valid)
    daily_predictions["protocol"]="daily_one_step"
    daily_predictions["model"]="ridge_alpha_10"
    series=pd.read_csv(data/"serie_diaria_sku.csv",parse_dates=["date"])
    series=series.loc[series.date.le(valid.target_date.max())].copy()
    rec=recursive_forecast(model,series,origin,30)
    truth=valid[["sku","target_date","target_sales_qty"]].rename(columns={"target_sales_qty":"actual_sales_qty"})
    rec=rec.merge(truth,on=["sku","target_date"],validate="one_to_one")
    assert rec.actual_sales_qty.notna().all() and len(rec)==len(valid)
    rec["protocol"]="fixed_origin_30_days";rec["model"]="ridge_alpha_10"
    # Las referencias guardadas se verifican contra las mismas etiquetas reales de validation.
    baseline=pd.read_csv(base/"predicciones_validacion_baselines.csv",parse_dates=["target_date"])
    check=baseline.merge(truth,on=["sku","target_date"],suffixes=("","_check"),validate="many_to_one")
    assert np.allclose(check.actual_sales_qty,check.actual_sales_qty_check)
    common=["protocol","model","sku","target_date","actual_sales_qty","predicted_sales_qty"]
    preds=pd.concat([baseline[common],daily_predictions[common],rec[common]],ignore_index=True)
    metrics=summarize(preds)
    # Error de cantidades acumuladas, por producto y horizonte.
    totals=[]
    for (name,sku),part in preds.loc[preds.protocol.eq("fixed_origin_30_days")].groupby(["model","sku"]):
        ordered=part.sort_values("target_date")
        for horizon in [7,15,30]:
            sub=ordered.iloc[:horizon]
            observed=float(sub.actual_sales_qty.sum());forecast=float(sub.predicted_sales_qty.sum())
            totals.append({"model":name,"sku":sku,"horizon_days":horizon,
              "actual_total":observed,"predicted_total":forecast,
              "absolute_error_total":abs(forecast-observed),"signed_error_total":forecast-observed})
    pd.DataFrame(totals).to_csv(output/"errores_acumulados_por_sku.csv",index=False,float_format="%.10g")
    preds.to_csv(output/"predicciones_validacion.csv",index=False,date_format="%Y-%m-%d",float_format="%.10g")
    rec.to_csv(output/"pronostico_recursivo_30_dias_validacion.csv",index=False,date_format="%Y-%m-%d",float_format="%.10g")
    metrics.to_csv(output/"comparacion_validacion.csv",index=False,float_format="%.10g")
    by_sku=[]
    for protocol,part in metrics.loc[metrics.sku.ne("ALL")].groupby("protocol"):
        for sku,sub in part.groupby("sku"):
            reference=sub.loc[sub.model.ne("ridge_alpha_10")].sort_values("MAE").iloc[0]
            candidate=sub.loc[sub.model.eq("ridge_alpha_10")].iloc[0]
            by_sku.append({"protocol":protocol,"sku":sku,"best_reference":reference.model,
              "reference_MAE":float(reference.MAE),"ridge_MAE":float(candidate.MAE),
              "ridge_improves_MAE":bool(candidate.MAE<reference.MAE),
              "improvement_pct":float(100*(reference.MAE-candidate.MAE)/reference.MAE)})
    pd.DataFrame(by_sku).to_csv(output/"comparacion_por_sku.csv",index=False,float_format="%.10g")
    coeffnames=[*config["numeric_features"],*[f"sku={sku}" for sku in model.sku_levels]]
    pd.DataFrame({"encoded_feature":coeffnames,"coefficient":model.coef,
      "scale_note":["per_training_standard_deviation"]*len(config["numeric_features"])+["indicator_0_1"]*len(model.sku_levels)
      }).to_csv(output/"coeficientes_modelo.csv",index=False,float_format="%.10g")
    comparisons=[]
    for protocol,part in metrics.loc[metrics.sku.eq("ALL")].groupby("protocol"):
        reference=part.loc[~part.model.eq("ridge_alpha_10")].sort_values("MAE").iloc[0]
        ridge=part.loc[part.model.eq("ridge_alpha_10")].iloc[0]
        comparisons.append({"protocol":protocol,"best_reference_by_MAE":reference.model,
          "reference_MAE":float(reference.MAE),"ridge_MAE":float(ridge.MAE),
          "ridge_improvement_pct":float(100*(reference.MAE-ridge.MAE)/reference.MAE),
          "ridge_beats_best_reference_on_MAE":bool(ridge.MAE<reference.MAE)})
    receipt={"experiment_id":"01","candidate":"Ridge, alpha=10, fixed before validation",
      "training_rows":len(train),"validation_rows":len(valid),"numeric_features":len(config["numeric_features"]),
      "categorical_features":["sku"],"encoded_columns":len(model.coef),"forecast_origin":str(origin.date()),
      "validation_end":str(valid.target_date.max().date()),"test_metrics_computed":False,
      "comparisons":comparisons,"final_model_selected":False,
      "limits":["synthetic source data","single main validation origin",
        "point forecast recursion can distort intermittency","no prediction intervals",
        "no hyperparameter tuning and no final test evaluation",
        "coefficients show conditional associations, not causal effects"]}
    (output/"resumen_experimento.json").write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding="utf-8")
    print(metrics.loc[metrics.sku.eq("ALL")].to_string(index=False))
    print(json.dumps(comparisons,ensure_ascii=False,indent=2))
    return model,metrics,preds

if __name__=="__main__":
    run(Path(__file__).resolve().parent)

