# دليل التشغيل

```powershell
docker compose -p trendova-req3 --profile req4 --profile test --profile obs up -d --build --scale app=3 --scale worker=3
docker compose -p trendova-req3 --profile req4 --profile test --profile obs ps
python scripts/demo_req6.py --quick
docker compose -p trendova-req3 --profile req4 --profile test --profile obs run --rm --no-deps tester tests/req6 -m req6 -v -s
```

- API: http://localhost:8000 (استخدم localhost فقط)
- Grafana: http://localhost:3000؛ admin وكلمة المرور من `GRAFANA_ADMIN_PASSWORD`، أو viewer مجهول للديمو المحلي.
- Prometheus: http://localhost:9090
- Alertmanager: http://localhost:9093
- Loki: http://localhost:3100
- Mailpit: http://localhost:8025

إيقاف آمن بلا حذف البيانات: `make obs-down`. لا تستخدم `down -v`. لإيقاف/تشغيل خدمة: نفس compose prefix ثم `stop inventory-service` و`start inventory-service`.

## Zabbix اختياري

أضيف Zabbix كطبقة read-only منفصلة ولا يغير Prometheus/Grafana/Loki. راجع `ZABBIX_AR.md` ثم شغّل `docker compose -p trendova-req3 -f docker-compose.zabbix.yml up -d`، وبعد جهوزية الواجهة شغّل `python scripts/zabbix_setup.py --verify-scope`. للإيقاف استخدم نفس الملف مع `stop` فقط.
