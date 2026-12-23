"""Repeated grouped holdout validation for MatchRN workforce research models."""
from bestflow.artifacts import artifact_root
import argparse, json
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GroupShuffleSplit
from train_matchrn_workforce import FEATURES, NASA, build_model

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--csv",required=True,type=Path)
    p.add_argument("--out",type=Path,default=artifact_root() / "matchrn/repeated_validation.json")
    p.add_argument("--repeats",type=int,default=10)
    p.add_argument("--test-size",type=float,default=.2)
    a=p.parse_args()
    if a.repeats<3: raise SystemExit("--repeats must be at least 3")
    df=pd.read_csv(a.csv)
    df["NASA_TLX_mean"]=df[NASA].apply(pd.to_numeric,errors="coerce").mean(axis=1)
    X=df[FEATURES]
    groups=df["HospID"]
    targets={"patient_assignment":"C2.9","nasa_tlx_workload":"NASA_TLX_mean"}
    output={}
    for target_name,target_col in targets.items():
        y=pd.to_numeric(df[target_col],errors="coerce")
        folds=[]
        for seed in range(100,100+a.repeats):
            splitter=GroupShuffleSplit(n_splits=1,test_size=a.test_size,random_state=seed)
            train,test=next(splitter.split(X,groups=groups))
            tr=train[y.iloc[train].notna().to_numpy()]
            te=test[y.iloc[test].notna().to_numpy()]
            if len(tr)<2 or len(te)<2: continue
            model=build_model(42 if target_name=="patient_assignment" else 43)
            model.fit(X.iloc[tr],y.iloc[tr])
            pred=model.predict(X.iloc[te])
            actual=y.iloc[te]
            baseline=np.repeat(float(y.iloc[tr].mean()),len(te))
            folds.append({
              "seed":seed,"train_hospitals":int(groups.iloc[train].nunique()),
              "test_hospitals":int(groups.iloc[test].nunique()),
              "train_rows":int(len(tr)),"test_rows":int(len(te)),
              "mae":float(mean_absolute_error(actual,pred)),
              "rmse":float(mean_squared_error(actual,pred)**.5),
              "r2":float(r2_score(actual,pred)) if actual.nunique()>1 else None,
              "mean_baseline_mae":float(mean_absolute_error(actual,baseline))})
        if len(folds)<3: raise RuntimeError(f"Only {len(folds)} valid folds for {target_name}")
        summary={}
        for metric in ("mae","rmse","r2","mean_baseline_mae"):
            vals=np.array([f[metric] for f in folds if f[metric] is not None],dtype=float)
            summary[metric]={"mean":float(vals.mean()),"std":float(vals.std(ddof=1)) if len(vals)>1 else 0.0,
                             "median":float(np.median(vals)),"min":float(vals.min()),"max":float(vals.max())}
        output[target_name]={"target":target_col,"folds_completed":len(folds),
          "folds_requested":a.repeats,"summary":summary,"fold_results":folds}
    result={"method":"Repeated GroupShuffleSplit by anonymized hospital ID",
      "test_fraction":a.test_size,"random_seeds":list(range(100,100+a.repeats)),
      "dataset_rows":int(len(df)),"hospitals":int(groups.nunique()),
      "note":"Repeated holdouts can share hospitals across different folds, but no hospital is shared between train and test within any fold. Fold metrics are descriptive and not independent samples.",
      "results":output}
    a.out.parent.mkdir(parents=True,exist_ok=True)
    a.out.write_text(json.dumps(result,indent=2),encoding="utf-8")
    print(json.dumps({k:{"folds_completed":v["folds_completed"],"summary":v["summary"]} for k,v in output.items()},indent=2))
if __name__=="__main__": main()
