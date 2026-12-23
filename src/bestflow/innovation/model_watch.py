"""Retrospective prediction quality and change diagnostics."""
from datetime import date
from math import isfinite, sqrt
from bestflow.core.contracts import ModuleResult, ModuleStatus

def monitor(document):
    if not isinstance(document,dict) or set(document)!={"observations"}:
        raise ValueError("Provide observations only")
    rows=document["observations"]
    if not isinstance(rows,list) or not 4<=len(rows)<=10000:
        raise ValueError("observations must contain 4..10000 predictions")
    parsed=[]
    for i,r in enumerate(rows):
        if not isinstance(r,dict) or set(r)!={"date","actual","predicted","baseline"}:
            raise ValueError(f"observations[{i}] invalid shape")
        try: d=date.fromisoformat(r["date"])
        except (ValueError,TypeError): raise ValueError("Expected ISO calendar dates") from None
        nums=[]
        for field in ("actual","predicted","baseline"):
            v=r[field]
            if type(v) not in (int,float) or not isfinite(v) or v<0 or v>1000000:
                raise ValueError(f"{field} must be a finite nonnegative count")
            nums.append(float(v))
        parsed.append((d,*nums))
    if len({x[0] for x in parsed})!=len(parsed):
        raise ValueError("Duplicate dates are unsupported")
    parsed.sort()
    middle=len(parsed)//2
    def metrics(values):
        n=len(values)
        errors=[p-a for _,a,p,_ in values]
        baseline=[abs(b-a) for _,a,_,b in values]
        return {"rows":n,"mae":round(sum(abs(e) for e in errors)/n,4),
                "rmse":round(sqrt(sum(e*e for e in errors)/n),4),
                "mean_error":round(sum(errors)/n,4),
                "baseline_mae":round(sum(baseline)/n,4)}
    first=metrics(parsed[:middle]);last=metrics(parsed[middle:]);overall=metrics(parsed)
    ratio=last["mae"]/max(first["mae"],0.000001)
    flags=[]
    if ratio>=1.25 and last["mae"]>first["mae"]:
        flags.append("error_growth_review")
    if overall["mae"]>=overall["baseline_mae"]:
        flags.append("baseline_outperforms_model")
    if abs(overall["mean_error"])>0.5*max(overall["mae"],0.000001):
        flags.append("directional_bias_review")
    return ModuleResult.create(module="model_watch",result_type="observed",
        data_as_of=parsed[-1][0].isoformat(),
        data_quality=ModuleStatus.PARTIAL if flags else ModuleStatus.OK,
        payload={"overall":overall,"earlier":first,"later":last,"mae_ratio":round(ratio,4),
                 "flags":flags},
        limitations=("Descriptive temporal half-split only; not a statistical drift test.",
                     "Values must represent matched forecast targets and observations; thresholds need local calibration.",
                     "No automatic retraining, clinical alerting or production model promotion.")).to_dict()
