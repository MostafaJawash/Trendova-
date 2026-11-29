# سيناريو المناقشة

1. افتح Grafana وشغّل `python scripts/demo_req6.py --quick`؛ اشرح أن metrics تجيب «كم»، logs «ماذا حدث»، alerts «متى أعرف».
2. شغّل load_500 وراقب requests/instance وp95 و5xx والطابور. لا تقل رقماً إلا من الشاشة أو results.
3. أوقف inventory-service مؤقتاً، وانتظر ServiceDown، ثم أعده. التنبيه يبقى مستقلاً عن الخدمة المتوقفة لأن Prometheus خارجي عنها.
4. أنشئ طلباً بمعرف معلوم ثم `python scripts/trace.py <id>` أو LogQL المذكور في LOGGING_AR.
5. شغّل `python scripts/grep_secrets.py` أمام المدرس. لا نسجل password/token/header/body؛ البريد masked.
6. `/metrics` عام يرجع 404 لأن المقاييس تكشف بنية النظام؛ Prometheus يصل إليها داخلياً.

الأوامر الكاملة: `python scripts/demo_req6.py`، السريع `--quick`، والنتائج المحفوظة `--from-results`.
