# مدیریت پیکربندی

## اقلام پیکربندی (Configuration Items)
| شناسه | قلم | محل |
|---|---|---|
| CI-01 | کد منبع برنامه | `app.py`، `migrations.py` |
| CI-02 | رابط کاربری | `templates/`، `static/` |
| CI-03 | ساختار پایگاه داده | ثابت `SCHEMA` در `app.py` و `migrations.py` |
| CI-04 | پیکربندی و وابستگی‌ها | `requirements.txt`، `.gitignore`، `.gitattributes` |
| CI-05 | موارد آزمون | `tests/`، `scripts/run_tests.py` |
| CI-06 | مستندات | `README.md`، `docs/` |
| CI-07 | اطلاعات نسخه | `VERSION`، `CHANGELOG.md`، Tagها |

خارج از کنترل نسخه: `tasks.db` (داده کاربر)، پشتیبان‌های `*.bak`، محیط مجازی، `__pycache__` و `.env` (اطلاعات محرمانه).

## خط مبنا
Tag با نام `v1.0.0` وضعیت نرم‌افزار در پایان فاز دوم و پیش از تغییرات فاز سوم را مشخص می‌کند.

## شماره‌گذاری نسخه (Semantic Versioning)
`MAJOR.MINOR.PATCH`. اولویت وظایف قابلیتی جدید و سازگار با داده‌های قبلی است، پس نسخه `1.1.0` است.

## شاخه‌ها و کنترل تغییر
- `main` فقط نسخه پایدار را نگه می‌دارد.
- هر تغییر: Issue، تحلیل تأثیر، تأیید هر دو عضو، Feature Branch، Pull Request، آزمون و بازبینی، ادغام با Merge Commit، Tag و Release.
- وضعیت درخواست با Label: `status:proposed` سپس `status:approved`، `status:in-progress`، `status:in-review` و `status:done`.
