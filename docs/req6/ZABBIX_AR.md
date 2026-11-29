# Zabbix الإضافي (اختياري وقراءة فقط)

Zabbix نظام مراقبة مستقل ومكمّل، وليس بديلاً عن Prometheus وGrafana. Prometheus يسحب `/metrics` ويغذي لوحات Grafana والتنبيهات الحالية؛ أما Zabbix فلديه قاعدة PostgreSQL وواجهة ويب خاصة به، ويجري فحوصات availability عبر agent أو عبر HTTP/TCP. تبقى مجموعة Prometheus + Alertmanager + Grafana + Loki هي النظام الرسمي ولا يُعدّل أي جزء منها.

```text
Browser http://localhost:8080
             |
        zabbix-web
             |
       zabbix-server ---- zabbix-db (own named volume)
             |                 
      HTTP / TCP checks on the Trendova Docker network
             |
  nginx, app x3, worker x3, RabbitMQ, Redis, DBs, inventory, observability services
             |
 zabbix-agent2 (optional; read-only Docker socket only, no host OS mounts)
```

## الإعداد والتشغيل

أضف في `.env` قيماً قوية لا تُرفع إلى Git:

```dotenv
ZABBIX_DB_PASSWORD=replace-with-a-strong-password
ZABBIX_ADMIN_PASSWORD=replace-with-a-strong-password
ZABBIX_ALERT_MODE=mailpit
ZABBIX_DOCKER_SOCKET=on
```

عند `ZABBIX_DOCKER_SOCKET=on` فعّل profile الوكيل أيضاً، لأن Docker Compose لا يستطيع تحويل خدمة إلى غير موجودة اعتماداً على متغير داخل ملف واحد. هذا هو الاستدعاء الآمن للبدء؛ لا تشغله مع ملف compose الرئيسي:

```powershell
$env:COMPOSE_PROFILES='zabbix-docker'
docker compose -p trendova-req3 -f docker-compose.zabbix.yml up -d
python scripts/zabbix_setup.py
python scripts/zabbix_setup.py --verify-scope
python scripts/zabbix_setup.py --status
```

عندما يكون `ZABBIX_DOCKER_SOCKET=off` لا تفعّل profile: لا يُشغّل agent2 ولا يُركّب socket، وتبقى فحوصات HTTP/TCP فقط مع أسماء `app-1..3` و`worker-1..3` الثابتة.

قد يظهر تحذير orphan containers لأن هذا ملف compose منفصل على نفس project؛ هذا متوقع وغير مؤذٍ. لا تستخدم `--remove-orphans`. الإقاف الآمن:

```powershell
docker compose -p trendova-req3 -f docker-compose.zabbix.yml stop
```

أول تشغيل يبني Zabbix مخطط قاعدة البيانات وقد يأخذ دقائق على جهاز بطيء؛ يحتاج ذاكرة إضافية. افتح [http://localhost:8080](http://localhost:8080)، سجل الدخول باسم `Admin` وكلمة المرور من `.env` (لا يطبعها السكربت)، ثم راجع Problems وMonitoring > Hosts وDashboards > Trendova overview.

## الخدمات التي يراقبها

| Host | نوع الفحص | الفاصل | التنبيه | الشدة |
|---|---|---:|---|---|
| nginx | HTTP `/nginx-health`، وحالة container عند تفعيل socket | 30s | غير متاح/غير عامل | High |
| app-1..3 | HTTP داخلي `/health`، وحالة container اختيارياً | 30s | instance down أو health غير سليم | High |
| worker-1..3 | TCP 9100، وحالة/restarts اختيارياً | 30s/60s | down أو restart | High |
| rabbitmq | Management API للـ node والـ queues والـ consumers | 60s | node down، backlog > 20، DLQ growing | Average/High |
| redis | Redis plugin PING/INFO مع agent أو TCP 6379 | 30s/60s | unreachable أو memory قرب maxmemory | High/Warning |
| db, db-replica, inventory-db | TCP فقط وحالة container اختيارياً | 30s | port/container down | High |
| inventory-service | TCP 50051 وحالة container اختيارياً | 30s | down | High |
| mailpit, soketi, prometheus, alertmanager, grafana, loki | HTTP أو TCP وحالة container اختيارياً | 30s | unavailable | High |

قيمة RabbitMQ backlog هي `20` نفسها المستخدمة في قاعدة Prometheus QueueBacklog. تنفذ فحوصات app `/health` الداخلية طلباً صغيراً كل 30 ثانية؛ لذلك تظهر كحجم ضئيل من طلبات `/health` في `http_requests_total`، ولا يمر nginx health عبر `/health` كي لا يشوّه توزيع الطلبات.

## النطاق والأمان

لا يراقب Zabbix جهازك: لا CPU أو ذاكرة أو قرص أو شبكة أو processes للـ PC أو Docker VM. لا يوجد mount لـ `/proc` أو `/sys` أو `/` أو `/etc` أو مجلد Windows، ولا ترتبط قوالب Linux/OS. الـ Docker socket، عند `on`، read-only لكنه امتياز حساس؛ يقتصر السكربت على حالة/restart containers لمشروع `trendova-req3` ولا ينشئ عناصر daemon-wide مثل images أو disk/data usage. عند `off` لا يوجد socket ولا agent.

المراقبة العميقة للـ DB معطلة. خيار `--with-db-users` موثق لكنه لا ينفذ افتراضياً ولا يكتب أي قاعدة بيانات؛ استخدمه فقط بعد مراجعة منفصلة إذا احتجت مستخدمي read-only وreplication lag.

التنبيهات البريدية تستخدم `ALERT_EMAIL_TO`. الوضع الافتراضي `mailpit` عبر `mailpit:1025`. وضع `real` يعيد استخدام SMTP التطبيق: SSL ضمني على 465 عندما `SMTP_SSL=true` وSTARTTLS على 587 خلاف ذلك. لا تطبع كلمات المرور.

## اختبار يدوي بعد التشغيل فقط

لإظهار trigger يدوياً: أوقف inventory-service، راقب Problems بعد نحو 30 ثانية (وقد تحتاج دورتين بسبب hysteresis)، ثم أعده:

```powershell
docker stop trendova-req3-inventory-service-1
docker start trendova-req3-inventory-service-1
```

لم يُنفّذ هذا الاختبار في هذا التسليم.

## أسئلة شائعة

- **Prometheus أم Zabbix؟** الأول pull metrics ولوحات Grafana الرسمية؛ الثاني UI وقاعدة بيانات وفحوص agent/agentless إضافية.
- **Agent أم agentless؟** HTTP/TCP وRabbitMQ API agentless؛ agent2 اختياري لحالة Docker فقط.
- **ما معنى التنبيه؟** يعني فشل availability أو تجاوز queue؛ ليس قياساً لصحة جهازك.
- **كيف نمنع flapping؟** intervals لا تقل عن 30s وتعابير `max/min` على نافذة دقيقتين قبل التنبيه/التعافي.
- **لماذا socket read-only؟** يسمح بحالة containers لا بإدارتها، لكنه يظل surface حساس ولذلك يمكن تعطيله.
- **لماذا DB deep monitoring off؟** لا ننشئ مستخدمين ولا ننفذ SQL في النطاق الافتراضي.
