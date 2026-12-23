# BestFlow | تحلیل جریان بیمار و ظرفیت بیمارستان

BestFlow ابزار پژوهشی تحلیل عملیات بیمارستان است. با داشبورد محلی می‌توانید زمان انتظار اورژانس، رویدادهای پذیرش و ترخیص و پوشش شیفت‌ها را با دادهٔ مصنوعی بررسی کنید. بستهٔ `inno_medical_bedflow` نیز پیش‌بینی هفت‌روزهٔ اشغال تخت و آزمایش‌های اشغال اتاق را از خط فرمان اجرا می‌کند.

**هدف بعدی پروژه: [TRL 5 — اعتبارسنجی در محیط مرتبط](docs/TRL.md#trl5)**  
وضعیت فعلی هستهٔ پیش‌بینی تخت TRL 4 است. ارزیابی عملکرد در محیط نمایندهٔ بیمارستان هدف هنوز مستند نشده است.

> **دامنهٔ استفاده** — شواهد [TRL 4](docs/TRL.md) به هستهٔ آزمایشگاهی با دادهٔ مصنوعی مربوط است. اتصال زنده به HIS/EHR، احراز هویت و ممیزی دسترسی در این نسخه پیاده نشده‌اند. سرور را فقط روی رایانهٔ محلی اجرا کنید. اطلاعات هویتی و بالینی واقعی وارد نکنید. خروجی‌ها برای تصمیم‌گیری بالینی، ترخیص یا تعیین تعداد ایمن کارکنان اعتبارسنجی نشده‌اند.

[معرفی محصول](BESTFLOW.md) · [معماری](docs/BESTFLOW_ARCHITECTURE.md) · [فهرست ماژول‌ها](docs/BESTFLOW_MODULE_CATALOG.md) · [نقشهٔ راه](docs/BESTFLOW_ROADMAP.md)

[راهنمای ساختار داده‌ها و آماده‌سازی ICU و Utah](data/README.md)

## راه‌اندازی داشبورد

Python 3.10 یا بالاتر لازم است. CI از Python 3.12 استفاده می‌کند. دستورها را در ریشهٔ مخزن، روی شاخه‌ای که پوشهٔ `src/bestflow` را دارد، اجرا کنید. نصب پایه برای نمایش دمو کافی است.

**Linux و macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e .
```

**Windows PowerShell**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
```

سپس در همان محیط سرور را راه‌اندازی کنید.

```bash
python -c "from wsgiref.simple_server import make_server; from bestflow.api import create_app; make_server('127.0.0.1', 8000, create_app()).serve_forever()"
```

[داشبورد محلی](http://127.0.0.1:8000/dashboard) را باز کنید و **Load demo data** را بزنید. گزینهٔ **Refresh** نمونه‌های مصنوعی را دوباره تولید می‌کند. برای توقف سرور از Ctrl+C استفاده کنید. اگر پنل‌های پژوهشی MatchRN یا ICU در دسترس نبودند، بخش فایل‌های مدل را ببینید.

## قابلیت‌ها و API

[راهنمای داشبورد](docs/BESTFLOW_DASHBOARD.md) و [مستندات API](docs/BESTFLOW_API.md) جزئیات بیشتری دارند. درخواست‌های POST باید با `Content-Type: application/json` ارسال شوند.

| کاربرد | مسیر |
|---|---|
| وضعیت سرویس و فهرست ماژول‌ها | `GET /health` و `GET /api/v1/modules` |
| زمان انتظار و مدت حضور در اورژانس | `POST /api/v1/emergency/summary` |
| شمارش پذیرش، انتقال و ترخیص | `POST /api/v1/patient-flow/summary` |
| پوشش شیفت برحسب نقش و ساعت کار | `POST /api/v1/workforce/coverage` |
| پیش‌بینی حجم رویدادهای بیمار | `POST /api/v1/patient-flow/forecast` |
| پیش‌بینی تقاضای نیروی انسانی | `POST /api/v1/workforce/forecast` |
| ارزیابی و پیش‌بینی پژوهشی MatchRN | `GET /api/v1/workforce/research-metrics` و `POST /api/v1/workforce/research-predict` |
| نتایج تاریخی ظرفیت ICU | `GET /api/v1/icu-capacity/research-metrics` |

### قواعد پیش‌بینی ساعتی

- برای هر نقش یا نوع رویداد، دست‌کم ۴۹ مشاهدهٔ ساعتی متوالی در یک بازهٔ مشترک ارسال کنید. افق پیش‌بینی از ۱ تا ۱۶۸ ساعت است.
- زمان‌ها باید شامل اختلاف با UTC باشند. آخرین مشاهده باید حداکثر در زمان `as_of` و کمتر از یک ساعت پیش از آن ثبت شده باشد. `data_as_of` زمان آخرین مشاهده را نشان می‌دهد و پیش‌بینی از ساعت بعد شروع می‌شود.
- تاریخچهٔ ناقص یا قدیمی، مقادیر منفی برای شمارش‌ها و اعداد نامتناهی یا `NaN` باعث پاسخ HTTP 400 می‌شوند.
- نوار خطای ۹۰٪ از خطاهای یک‌گام‌به‌جلو به دست می‌آید. پوشش آن برای افق‌های چندساعته تضمین نشده است. [روش انتخاب مدل و محدودیت‌ها](docs/BESTFLOW_FORECASTING_MODELS.md)

## اجرای آزمایش‌ها

برای مقایسهٔ مدل با خط مبنا به تفکیک روزهای ۱ تا ۷، [راهنمای بازپخش یک بخش](docs/WARD_REPLAY.md) و [گزارش مصنوعی](docs/ward_replay_synthetic.json) را ببینید.

### هستهٔ آزمایشگاهی

```bash
python -m inno_medical_bedflow demo
python -m inno_medical_bedflow generate --out data/sample --seed 0
python -m inno_medical_bedflow validate --no-write
```

دستور دوم فایل‌های نمونه را بازنویسی می‌کند. دستور سوم کاهش خطای پیش‌بینی و عملکرد هشدار ازدحام را روی سه مجموعهٔ مصنوعی می‌سنجد. پیش‌بینی اشغال یک بخش به حداقل یک اقامت پایان‌یافته نیاز دارد. [کارت دادهٔ مصنوعی](docs/DATA_CARD.md) · [گزارش اعتبارسنجی](docs/VALIDATION.md)

### اشغال اتاق در دانشگاه Utah

فایل Excel در [پوشهٔ دادهٔ Utah](data/external/utah_adt/README.md) قرار دارد. داده شامل ۵۶ روز مطالعه و ۲۰ شناسهٔ اتاق است. از این داده نمی‌توان ظرفیت تخت فعال یا درصد اشغال بخش‌ها را محاسبه کرد.

```bash
python -m inno_medical_bedflow prepare-utah
python -m inno_medical_bedflow backtest-utah
python -m inno_medical_bedflow sensitivity-utah
python scripts/train_utah_occupancy.py
```

[منبع و شرایط استفاده](https://doi.org/10.7278/S50d-6wz0-jk8j) · [آماده‌سازی](docs/UTAH_INGESTION.md) · [نتایج](docs/UTAH_REAL_DATA_EXPERIMENT.md) · [تحلیل حساسیت](docs/UTAH_SENSITIVITY.md) · [پایداری مدل](docs/UTAH_ROBUSTNESS_ANALYSIS.md)

### فایل‌های مدل و پژوهش‌های اختیاری

پوشهٔ پیش‌فرض فایل‌های تولیدشده `data/processed/` است. برای تغییر مسیر، متغیر محیطی `BESTFLOW_ARTIFACT_ROOT` را پیش از اجرای اسکریپت‌ها و سرور به یک پوشهٔ محلی مورد اعتماد تنظیم کنید. گزینه‌های صریح `--input` و `--out` بر مسیر پیش‌فرض اولویت دارند. فایل‌های Joblib را فقط از منبع مورد اعتماد بارگذاری کنید.

| زیرپوشه | فایل‌های مورد انتظار |
|---|---|
| `utah_adt/` | `daily_occupancy_metrics.csv` و `trained_model.json` |
| `matchrn/` | `metrics.json`، `repeated_validation.json` و دو مدل Joblib |
| `rki_icu/` | `trained_model.json` |

داده‌های خام MatchRN و RKI و مدل‌های آموزش‌دیدهٔ آن‌ها در Git ذخیره نشده‌اند. در نبود فایل لازم، مسیر پژوهشی مربوط به آن HTTP 503 برمی‌گرداند. برای بازتولید، ابتدا فایل‌های منبع را طبق مستندات تهیه کنید.

**[MatchRN](docs/MATCHRN_WORKFORCE_EXPERIMENT.md)** از پیمایش سال ۲۰۱۸ در ۲۶ بیمارستان سوئیس استفاده می‌کند. پیش از بازاستفاده، تفاوت مجوز ذکرشده در مستندات و [صفحهٔ داده](https://doi.org/10.5281/zenodo.15248072) را بررسی کنید. مسیر نمونهٔ CSV را با مسیر محلی جایگزین کنید.

```bash
python -m pip install -e ".[workforce-ml]"
python scripts/train_matchrn_workforce.py --csv path/to/Nurse_shift_staffing_workloadMatchRN_2018.csv
python scripts/validate_matchrn_grouped.py --csv path/to/Nurse_shift_staffing_workloadMatchRN_2018.csv --repeats 10
```

**[RKI/DIVI](docs/RKI_ICU_CAPACITY_EXPERIMENT.md)** ظرفیت تجمیعی ICU بزرگسالان آلمان را تا ۴ آوریل ۲۰۲۳ بررسی می‌کند. برای استخراج نسخهٔ تاریخی همراه پروژه، ابتدا `python -m bestflow.prepare_icu` را اجرا کنید.

```bash
python -m pip install -e ".[icu-ml]"
python scripts/train_rki_icu.py
```

## مقایسه مدل‌های پیش‌بینی تخت نیویورک

[گزارش مقایسه Ridge، Random Forest، XGBoost و LightGBM](docs/NY_MODEL_COMPARISON.md) و [نتایج هر افق](models/ny_herds/comparison.json) در دسترس است. مدل‌های منتخب در داشبورد بخش NY bed forecasts برای بازپخش تاریخی ۲۰۲۵ قابل استفاده‌اند.

## آزمون‌ها و CI

```bash
python -m unittest discover -s tests -v
```

آزمون‌های پیش‌فرض رفتار API را با فایل‌های آزمایشی و در غیاب مدل بررسی می‌کنند. سه آزمون وابسته به نسخهٔ مشخص داده‌های MatchRN و RKI در حالت پیش‌فرض اجرا نمی‌شوند (skipped). پس از تولید همهٔ فایل‌های این دو پژوهش، برای اجرای کامل از دستور زیر استفاده کنید.

```bash
BESTFLOW_RUN_RESEARCH=1 python -m unittest discover -s tests -v
```

در PowerShell ابتدا `$env:BESTFLOW_RUN_RESEARCH = "1"` را تنظیم و سپس دستور عادی آزمون را اجرا کنید. [گردش کار CI](.github/workflows/ci.yml) با هر push یا pull request آزمون‌های پیش‌فرض، اعتبارسنجی مصنوعی، پردازش Utah و تولید فایل مدل در مسیر سفارشی را بررسی می‌کند.

## ساختار کد

- [BestFlow](src/bestflow/) شامل API، قراردادهای خروجی، مدل‌های ساعتی و ماژول‌های عملیاتی است.
- [Bedflow](src/inno_medical_bedflow/) شامل ابزار خط فرمان، شبیه‌سازی و تحلیل Utah است.
- [داشبورد](frontend/index.html)، [اسکریپت‌های آموزش](scripts/) و [آزمون‌ها](tests/) جدا نگهداری می‌شوند.
- [اتصال اختیاری PostgreSQL](docs/BESTFLOW_POSTGRES.md) برای ذخیرهٔ نتایج تجمیعی طراحی شده است. API به‌طور خودکار نتایج را ذخیره نمی‌کند.
