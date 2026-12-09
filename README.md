# سامانه چندعاملی تولید داستان کودک (AutoGen + AvalAI)

سه عامل مستقل (Author، Editor، Storyteller) با AutoGen AgentChat:
نویسنده پیش‌نویس می‌نویسد، ویراستار با معیارهای مشخص بازخورد می‌دهد، نویسنده (حداکثر ۲ دور) اصلاح می‌کند، داستان‌گو نسخه‌ی تأییدشده را برای بلندخوانی بازنویسی می‌کند و ویراستار یک بار دیگر آن را بررسی می‌کند.

## نصب
```
python -m venv .venv
.venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

## تنظیم AvalAI (متغیرهای محیطی)
کلید هرگز داخل کد یا مخزن قرار نمی‌گیرد. فایل `.env.example` را به `.env` کپی کنید و مقدار بدهید:

| متغیر | توضیح |
|---|---|
| `AVALAI_API_KEY` | کلید API (الزامی) |
| `AVALAI_BASE_URL` | پیش‌فرض: `https://api.avalai.ir/v1` |
| `AVALAI_MODEL` | پیش‌فرض: `gpt-4o-mini` |

یا مستقیم در Windows: `set AVALAI_API_KEY=...`

## اجرا
```
python main.py --input input.json --output output.json
```
نمونه ورودی‌ها در `examples/`، لاگ تعامل عامل‌ها در `logs/<story_id>.log`.

## ساختار
- `main.py` — رابط خط فرمان
- `pipeline.py` — گردش کار و کنترل دورها
- `agent_roles/` — تعریف سه عامل
- `prompts/` — دستورالعمل سیستمی هر عامل
- `examples/` — ورودی و خروجی نمونه
- `logs/` — لاگ تعامل عامل‌ها
- `report.md` — گزارش معماری
