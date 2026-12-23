# راهنمای داده‌های BestFlow

| محل | کاربرد | ثبت در Git |
|---|---|---|
| [external/ny_herds](external/ny_herds/) | ظرفیت و اشغال بیمارستان‌های نیویورک در ۲۰۲۲ و ۲۰۲۵ | بله |
| [sample](sample/) | نمونه‌های مصنوعی اقامت و بخش | بله |
| [external/utah_adt](external/utah_adt/) | فایل اصلی و مستندات اشغال اتاق Utah | بله |
| [external/rki_national](external/rki_national/) | آرشیو رسمی ملی ظرفیت ICU آلمان تا ۲۲ دسامبر ۲۰۲۶ (CC BY 4.0)، ۷٬۴۰۷ رکورد | بله |
| [external/rki_icu](external/rki_icu/) | بستهٔ نسخه‌دار ICU، مجوز و مدل تاریخی | بله |
| `raw/rki_icu/2023-04-04/` | دادهٔ ملی سازگار با آموزش مدل | محلی |
| `raw/rki_icu/2026-12-21/` | داده‌های ملی و ایالتی با ساختار جدید | محلی |
| `processed/{utah_adt,rki_icu,matchrn}/` | نتایج، شاخص‌ها و مدل‌های قابل بارگذاری | محلی |
| `private/` و `reports/` | مسیرهای محلی مستثنا از Git | محلی |

## آماده‌سازی

در ریشهٔ مخزن پس از نصب با `python -m pip install -e .` اجرا کنید.

```bash
python -m bestflow.prepare_icu
python -m inno_medical_bedflow prepare-utah
python scripts/train_utah_occupancy.py
```

ابزار ICU صحت SHA-256 بسته را کنترل می‌کند. فایل یکسان را نگه می‌دارد و اگر مقصد محتوای متفاوتی داشته باشد، پیش از نوشتن متوقف می‌شود. برای تعیین مسیر خروجی مدل‌ها، متغیر `BESTFLOW_ARTIFACT_ROOT` را در فرایند آماده‌سازی و سرور یکسان تنظیم کنید. گزینهٔ `--raw` محل استخراج دادهٔ خام را تغییر می‌دهد. در این صورت مسیر CSV تاریخی را هنگام آموزش با `--input` مشخص کنید.

برای بازآموزی اختیاری ICU با ورودی تاریخی، خروجی جداگانه تعیین کنید تا مدل جاری حفظ شود.

```bash
python -m pip install -e ".[icu-ml]"
python scripts/train_rki_icu.py --out data/processed/rki_icu/refit.json
```

دادهٔ MatchRN در این مخزن توزیع نمی‌شود. [راهنمای MatchRN](../docs/MATCHRN_WORKFORCE_EXPERIMENT.md) و [قرارداد ورودی بخش](../docs/WARD_REPLAY.md) را ببینید. فایل واقعی بیمارستان باید در محیط مجاز خارج از مخزن بماند. مستثنا کردن از Git جای کنترل دسترسی را نمی‌گیرد.
