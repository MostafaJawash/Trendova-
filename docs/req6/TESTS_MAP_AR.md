# خريطة الاختبارات

| الملف | ما يثبته | آخر نتيجة |
|---|---|---|
| test_metrics.py | targets والنسخ الثلاث وmetrics محجوبة خارجياً | 3 passed |
| test_dashboard.py | dashboard وqueries | 1 passed |
| test_alert_rules.py | القواعد والannotations | 1 passed |
| test_alerts_live.py | fault injection/restore | 1 passed؛ fire 30.027s/resolve 15.024s في full run |
| test_logs_json.py | JSON schema في الخدمات | 1 passed |
| test_correlation.py | الإنشاء والحفاظ على المعرف | 2 passed؛ order 310190 في full run |
| test_redaction.py | الحجب recursive | 1 passed |

العد الحقيقي لكل المشروع: **105 tests collected**. عد Req 6: **10 tests collected**. آخر تشغيل Req 6 كامل: **10 passed in 47.98s**. آخر regression خفيف خارج Req3/4/5/6: **20 passed, 1 skipped in 30.78s**.
