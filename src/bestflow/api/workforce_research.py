"""Local MatchRN workforce research metrics and inference adapters."""
import json
from math import isfinite
from bestflow.artifacts import artifact_root

FEATURES=["disziplin.di","C2.1","shiftlength","C2.6","C2.10.a","C2.10.b","C2.10.c","patients","RNs","other","age"]
CAT=["disziplin.di","C2.1"]

def _artifact_dir():
    return artifact_root() / "matchrn"

def workforce_research_metrics():
    try: m=json.loads((_artifact_dir()/"metrics.json").read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError): return None
    try:
        validation=json.loads((_artifact_dir()/"repeated_validation.json").read_text(encoding="utf-8"))
    except (OSError,json.JSONDecodeError):
        validation=None
    return {"module":"workforce_research_baseline","result_type":"observed",
      "data_quality":"partial","data_as_of":"2018","source":m.get("source"),
      "rows":m.get("rows"),"hospitals":m.get("hospitals"),"units":m.get("units"),
      "split":m.get("split"),"metrics":m.get("metrics"),"repeated_group_validation":validation,
      "model":m.get("model"),"limitations":m.get("limitations",[]),"license_note":m.get("license_note"),
      "interpretation":"Retrospective survey research baseline; not operational staffing guidance."}

def predict_workforce_research(document):
    if not isinstance(document,dict) or set(document)!={"model","features"}:
        raise ValueError("Request must contain only model and features")
    model_name=document["model"]
    artifacts={"patient_assignment":"matchrn_patient_assignment.joblib",
               "nasa_tlx_workload":"matchrn_nasa_tlx_workload.joblib"}
    if model_name not in artifacts: raise ValueError("model must be patient_assignment or nasa_tlx_workload")
    values=document["features"]
    if not isinstance(values,dict) or set(values)!=set(FEATURES):
        raise ValueError("features must contain exactly the documented MatchRN model input fields")
    for key,value in values.items():
        if value is None: continue
        if key in CAT:
            if not isinstance(value,str): raise ValueError(f"{key} must be text or null")
        elif isinstance(value,bool) or not isinstance(value,(int,float)) or abs(value) > 1e308 or not isfinite(value):
            raise ValueError(f"{key} must be numeric or null")
    path = _artifact_dir() / artifacts[model_name]
    if not path.is_file():
        raise RuntimeError("MatchRN model artifacts are not installed; train the dataset first")
    prediction = _predict(path, values)
    if not isfinite(prediction):
        raise RuntimeError("Research model returned a non-finite result")
    return {"module":"workforce_research_baseline","result_type":"predicted",
      "data_quality":"partial","model":model_name,"prediction":round(prediction,3),
      "limitations":LIMITATIONS}


def _predict(path, values):
    try:
        import joblib
        import pandas as pd
        estimator=joblib.load(path)
    except (ImportError,OSError,ValueError) as exc:
        raise RuntimeError("MatchRN model artifacts are not installed; train the dataset first") from exc
    return float(estimator.predict(pd.DataFrame([values], columns=FEATURES))[0])


LIMITATIONS = ["Research prediction from a survey-trained model; not a live staffing estimate.",
        "Do not use for rostering, safe-staffing decisions, clinical decisions or individual performance assessment.",
        "Input must not contain names, employee IDs or other direct identifiers."]
