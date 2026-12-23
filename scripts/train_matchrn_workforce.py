"""Train MatchRN workforce research baselines; raw data and artifacts stay local."""
from bestflow.artifacts import artifact_root
import argparse, json
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

FEATURES = ["disziplin.di","C2.1","shiftlength","C2.6","C2.10.a","C2.10.b","C2.10.c","patients","RNs","other","age"]
CAT = ["disziplin.di","C2.1"]
NUM = [x for x in FEATURES if x not in CAT]
NASA = ["C3.1","C3.2","C3.4","C3.5r","C3.6","C3.7"]

def build_model(seed):
    prep = ColumnTransformer([
        ("cat", Pipeline([("imputer",SimpleImputer(strategy="most_frequent")),("encoder",OneHotEncoder(handle_unknown="ignore"))]), CAT),
        ("num", SimpleImputer(strategy="median"), NUM)])
    return Pipeline([("prep",prep),("model",RandomForestRegressor(n_estimators=500,min_samples_leaf=3,max_features=.9,random_state=seed,n_jobs=-1))])

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--csv",required=True,type=Path)
    p.add_argument("--out",type=Path,default=artifact_root() / "matchrn")
    a=p.parse_args()
    df=pd.read_csv(a.csv)
    required=set(FEATURES+NASA+["C2.9","HospID","ID"])
    missing=sorted(required-set(df.columns))
    if missing: raise SystemExit(f"Missing columns: {missing}")
    source_columns=int(df.shape[1])
    df["NASA_TLX_mean"]=df[NASA].apply(pd.to_numeric,errors="coerce").mean(axis=1)
    X=df[FEATURES]
    train,test=next(GroupShuffleSplit(n_splits=1,test_size=.25,random_state=42).split(X,groups=df.HospID))
    a.out.mkdir(parents=True,exist_ok=True)
    targets={
      "patient_assignment":("C2.9",42,"matchrn_patient_assignment.joblib","Patients directly assigned to respondent on most recent shift"),
      "nasa_tlx_workload":("NASA_TLX_mean",43,"matchrn_nasa_tlx_workload.joblib","Mean of six available NASA-TLX dimensions")}
    metrics={}
    for name,(target,seed,filename,description) in targets.items():
        y=pd.to_numeric(df[target],errors="coerce")
        tr=train[y.iloc[train].notna().to_numpy()]
        te=test[y.iloc[test].notna().to_numpy()]
        ev=build_model(seed).fit(X.iloc[tr],y.iloc[tr])
        pred=ev.predict(X.iloc[te]); actual=y.iloc[te]
        metrics[name]={"target":target,"description":description,
          "test_mae":float(mean_absolute_error(actual,pred)),
          "test_rmse":float(mean_squared_error(actual,pred)**.5),
          "test_r2":float(r2_score(actual,pred)),
          "mean_baseline_mae":float(mean_absolute_error(actual,np.repeat(y.iloc[tr].mean(),len(actual)))),
          "test_rows":int(len(te))}
        joblib.dump(build_model(seed).fit(X[y.notna()],y[y.notna()]),a.out/filename)
    result={"dataset":"Nurse_shift_staffing_workloadMatchRN_2018","source":"https://doi.org/10.5281/zenodo.15248072",
      "source_year":2018,"rows":int(len(df)),"columns":source_columns,"derived_columns":["NASA_TLX_mean"],
      "hospitals":int(df.HospID.nunique()),"units":int(df.ID.nunique()),
      "split":{"method":"GroupShuffleSplit by HospID","random_state":42,"test_fraction":.25,
        "train_hospitals":int(df.iloc[train].HospID.nunique()),"test_hospitals":int(df.iloc[test].HospID.nunique()),
        "train_rows":int(len(train)),"test_rows":int(len(test))},
      "model":"RandomForestRegressor, 500 trees, min_samples_leaf=3","metrics":metrics,
      "license_note":"Supplied README states CC BY-NC 4.0 while current Zenodo metadata has displayed CC BY 4.0; verify governing license before reuse. Raw data are not committed.",
      "limitations":["Survey-based observational data, not a live roster or hourly time series.",
        "Hospital/unit identifiers are anonymized; dates are shifted.",
        "One held-out-hospital split only; repeated grouped and external validation remain necessary.",
        "Not a safe-staffing recommendation or clinical decision tool."]}
    (a.out/"metrics.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps(result,indent=2))

if __name__=="__main__": main()
