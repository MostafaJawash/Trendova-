# التنبيهات

القياسات التالية من التشغيل الحي بتاريخ 2026-11-28. نفذ `load_500.py` عدد 500 طلب: 500 نجاح، 0 خطأ، 54.28 req/s وp95=925.37ms. كان عمق الطابور الطبيعي صفراً بعد التفريغ.

| alert | threshold/window | normal measured | السبب |
|---|---|---|---|
| HighErrorRate | >5% خلال 1m، traffic >1 req/s، for 30s | 0/500 = 0% | أقل من 5% قد يرن على أخطاء عابرة؛ أعلى كثيراً يؤخر اكتشاف عطل مؤثر. fault proof الكامل NOT VERIFIED |
| QueueBacklog | ready >20 for 30s | 0 بعد الحمل | 20 يتجاوز burst صغير؛ حد أعلى يخفي تأخر البريد. قياس drain-rate تحت backlog ما زال NOT VERIFIED |
| ServiceDown | up=0 أو probe_success=0 for 20s | كل targets UP | توقف inventory أطلقه خلال 30.13s؛ أقل قد يرن على scrape عابر، والأعلى يؤخر الكشف |
| DeadLetterGrowing | زيادة خلال 5m، for 15s | email.dead=0 | أي DLQ يحتاج فحصاً لكن `for` يمنع flapping؛ fault proof NOT VERIFIED |

ServiceDown وصل فعلياً إلى Mailpit، ثم اختفى بعد إعادة الخدمة خلال 15.014s. لم يطلق أي alert أثناء حمل 500 الطبيعي.

Flapping هو تبدل alert بسرعة بين firing/resolved قرب الحد؛ تمنعه window و`for`. الاختبارات الآلية ترسل إلى Mailpit ولا ترسل بريداً حقيقياً.
