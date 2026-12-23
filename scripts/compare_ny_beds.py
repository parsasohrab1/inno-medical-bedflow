"""Compare four fixed estimators with a chronological 2022 validation split."""
import gzip
import json
from datetime import date
from pathlib import Path
import hashlib

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from xgboost import XGBRegressor
from lightgbm import LGBMRegressor
import sklearn, xgboost, lightgbm
from bestflow.models.ny_beds import dataset, features, DAY, FEATURES
from bestflow.models.ny_selected import estimate
from bestflow.data.ny_herds import ROOT

CUTOFF = date(2022, 6, 1)
OUT = Path(__file__).resolve().parents[1] / "models/ny_herds"


def rows(groups, unit, lead):
    values = []
    dates = []
    sites = []
    for (kind, site), history in groups.items():
        if kind != unit:
            continue
        for day in history:
            cap, target = history.get(day + lead * DAY, (0, 0))
            if cap <= 0:
                continue
            x = features(history, day, lead)
            if x is not None:
                values.append(x + [target])
                dates.append(day)
                sites.append(site)
    data = np.asarray(values, dtype=float)
    return data[:, :-1], data[:, -1], np.asarray(dates, dtype=object), np.asarray(sites)


class Ridge:
    def fit(self, x, y):
        p = np.eye(x.shape[1])
        p[0, 0] = 0
        self.weights = np.linalg.solve(x.T @ x + p, x.T @ y)
        return self

    def predict(self, x):
        return x @ self.weights


def candidates():
    return {
        "ridge": Ridge(),
        "random_forest": RandomForestRegressor(n_estimators=48, max_depth=7,
            min_samples_leaf=12, n_jobs=2, random_state=42),
        "xgboost": XGBRegressor(n_estimators=90, max_depth=5, learning_rate=.08,
            base_score=0, n_jobs=2, random_state=42, tree_method="hist"),
        "lightgbm": LGBMRegressor(n_estimators=90, max_depth=5, num_leaves=24,
            learning_rate=.08, verbosity=-1, n_jobs=2, random_state=42),
    }


def pack(name, model):
    if name == "ridge":
        return {"name": name, "weights": model.weights.tolist()}
    if name == "random_forest":
        def node(t, i):
            if t.children_left[i] < 0:
                return float(t.value[i].ravel()[0])
            return [int(t.feature[i]), float(t.threshold[i]), False,
                    node(t, t.children_left[i]), node(t, t.children_right[i])]
        trees = [node(t.tree_, 0) for t in model.estimators_]
        scale = 1 / len(trees)
    elif name == "xgboost":
        def node(t):
            if "leaf" in t:
                return t["leaf"]
            children = {c["nodeid"]: c for c in t["children"]}
            return [int(t["split"][1:]), t["split_condition"], True,
                    node(children[t["yes"]]), node(children[t["no"]])]
        trees = [node(json.loads(t)) for t in model.get_booster().get_dump(dump_format="json")]
        scale = 1
    else:
        def node(t):
            if "leaf_value" in t:
                return t["leaf_value"]
            assert t["decision_type"] == "<="
            return [t["split_feature"], t["threshold"], False,
                    node(t["left_child"]), node(t["right_child"])]
        trees = [node(t["tree_structure"]) for t in model.booster_.dump_model()["tree_info"]]
        scale = 1
    return {"name": name, "trees": trees, "scale": scale}


def metrics(pred, y):
    err = np.maximum(0, pred) - y
    return {"mae": float(abs(err).mean()), "rmse": float(np.sqrt((err**2).mean()))}


def run():
    train, test = dataset(2022), dataset(2025)
    models, results = {}, {}
    for unit in ["icu", "acute"]:
        models[unit], results[unit] = {}, {}
        for lead in range(1, 8):
            x, y, dates, _ = rows(train, unit, lead)
            z, actual, _, sites = rows(test, unit, lead)
            fit = dates + lead * DAY < CUTOFF
            val = dates >= CUTOFF
            scores = {}
            for name, m in candidates().items():
                m.fit(x[fit], y[fit])
                scores[name] = metrics(m.predict(x[val]), y[val])
            winner = min(scores, key=lambda n: scores[n]["mae"])
            selected = candidates()[winner].fit(x, y)
            portable = pack(winner, selected)
            # Verify portable inference against the native estimator on every test row.
            native = np.maximum(0, selected.predict(z))
            deployed = np.array([estimate(portable, r) for r in z])
            if not np.allclose(native, deployed, rtol=2e-5, atol=2e-4):
                raise ValueError(f"Portable prediction mismatch: {unit} {lead} {winner}")
            models[unit][str(lead)] = portable
            results[unit][str(lead)] = dict(selected=winner, validation=scores,
                validation_rows=int(val.sum()), fit_rows=int(fit.sum()), refit_rows=len(y),
                test_rows=len(actual), test_sites=len(set(sites)), test=metrics(deployed, actual),
                persistence=metrics(z[:, 1], actual))
            print(unit, lead, winner, results[unit][str(lead)]["test"], flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    report = dict(train_year=2022, validation_start=str(CUTOFF), test_year=2025,
        features=FEATURES, versions={"sklearn":sklearn.__version__,
        "xgboost":xgboost.__version__,"lightgbm":lightgbm.__version__,"numpy":np.__version__},
        source_sha256={f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in ROOT.glob("beds_*.csv.gz")},
        results=results)
    (OUT / "comparison.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    (OUT / "selected.json.gz").write_bytes(gzip.compress(json.dumps(models, separators=(",", ":"), allow_nan=False).encode(),mtime=0))


if __name__ == "__main__":
    run()
