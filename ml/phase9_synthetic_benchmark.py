"""Reproducible synthetic Phase 9 benchmark; metrics are not real-user performance."""
from __future__ import annotations
import json
import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.metrics import mean_absolute_error, mean_squared_error, precision_score, recall_score, f1_score
from sklearn.linear_model import LinearRegression

rng=np.random.default_rng(42)
# Forecast: daily series with mild trend + weekly pattern; chronological holdout.
n=240
x=np.arange(n)
series=np.maximum(0, 1800 + 2.1*x + 160*np.sin(2*np.pi*x/7) + rng.normal(0,120,n))
horizon=30
train=series[:-horizon]
actual=float(series[-horizon:].sum())
ma=float(train[-30:].mean()*horizon)
reg=LinearRegression().fit(np.arange(len(train)).reshape(-1,1),train)
trend=float(np.maximum(0,reg.predict(np.arange(len(train),len(series)).reshape(-1,1))).sum())
forecast={"moving_average":{"mae_minor":round(abs(actual-ma)),"rmse_minor":round(abs(actual-ma))},
          "linear_trend":{"mae_minor":round(abs(actual-trend)),"rmse_minor":round(abs(actual-trend))},
          "note":"One chronological synthetic holdout window; illustrative only, not a confidence interval or real-user metric."}
# Anomaly benchmark: generated normal purchases with injected large outliers.
normal=np.column_stack([rng.normal(1000,180,500),rng.normal(0,1,500)])
outliers=np.column_stack([rng.normal(4200,250,40),rng.normal(0,1,40)])
X=np.vstack([normal,outliers]); y=np.array([0]*len(normal)+[1]*len(outliers))
model=IsolationForest(contamination=0.08,random_state=42).fit(X)
pred=(model.predict(X)==-1).astype(int)
anomaly={"isolation_forest":{"precision":round(float(precision_score(y,pred)),4),"recall":round(float(recall_score(y,pred)),4),"f1":round(float(f1_score(y,pred)),4)},
         "note":"Synthetic labelled benchmark with injected high-amount outliers; not a real-world anomaly accuracy claim."}
print(json.dumps({"forecast":forecast,"anomaly":anomaly},indent=2))
