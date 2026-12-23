# New York staffed-bed occupancy forecasts

[Source and coverage](../data/external/ny_herds/README.md) · [Frozen coefficients and evaluation](../models/ny_herds/2022-ridge.json)

From the repository root after editable installation, run `python scripts/train_ny_beds.py`. Output: `data/processed/ny_herds/trained_model.json` or the corresponding path under BESTFLOW_ARTIFACT_ROOT.

Separate pooled ridge regressions (fixed alpha 1, raw counts, free intercept) for ICU and acute care at each calendar lead. Fit only on 2022. Evaluate frozen models on reported 2025 pairs at the same facility, using observations available through each origin within 2025. No imputed dates or cross-year windows. Features include current occupied and staffed beds, 7- and 28-day observed occupancy means and the mean for the target weekday over the trailing 28 days. Require positive capacity at origin and evaluation target and at least 3, 14 and 2 observations for the respective means. Predictions are floored at zero. Only matched forecasts enter either MAE.

|Unit|Days|Train pairs|Scored / eligible 2025 pairs|Sites tested|MAE beds|Persistence MAE|RMSE|
|---|---:|---:|---:|---:|---:|---:|---:|
|icu|1|37023|20616 / 22099|148|1.530|1.657|2.254|
|icu|2|32375|15312 / 16350|148|1.781|2.078|2.576|
|icu|3|31027|14720 / 15758|148|1.925|2.361|2.841|
|icu|4|30877|14721 / 15758|148|1.969|2.444|2.921|
|icu|5|31626|15312 / 16348|148|1.979|2.373|2.930|
|icu|6|35672|20317 / 21797|148|1.994|2.352|2.937|
|icu|7|39119|24879 / 26656|148|2.016|2.356|2.968|
|acute|1|44451|25515 / 27346|183|5.152|5.540|8.103|
|acute|2|38873|18951 / 20234|183|6.222|7.390|9.475|
|acute|3|37254|18220 / 19502|183|6.731|8.748|10.270|
|acute|4|37075|18221 / 19502|183|6.982|9.191|10.804|
|acute|5|37975|18951 / 20232|183|6.956|8.621|10.866|
|acute|6|42832|25146 / 26976|183|7.075|8.360|10.990|
|acute|7|46969|30793 / 32989|183|7.230|8.216|11.145|

```python
import json
from pathlib import Path
from bestflow.models.ny_beds import dataset, predict
model = json.loads(Path("models/ny_herds/2022-ridge.json").read_text())
series = dataset(2025)["icu", "000583"]
print(predict(model["models"]["icu"], series, max(series)))
```

None means insufficient history. Weekend targets are particularly underrepresented. Reporting gaps and repeated sites limit generalization. Scores are pooled by pair, not hospital averages. This retrospective temporal evaluation does not establish performance on unseen hospitals, validate patient-level workflows or authorize operational use.
