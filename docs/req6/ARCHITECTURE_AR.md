# معمارية المراقبة

```text
client -> nginx -> app x3 -> gRPC inventory
                    |-> outbox -> RabbitMQ -> worker x3 -> SMTP
app/worker/RabbitMQ/inventory probe -> Prometheus -> Grafana
                                      Prometheus -> Alertmanager -> Mailpit/email
Docker stdout -> Promtail -> Loki -> Grafana Explore
```

ينشئ nginx `X-Correlation-ID` إن لم يرسله العميل. يحفظه التطبيق في سياق الطلب، ويرسله إلى inventory في gRPC metadata، ويحفظه في outbox ثم يضعه في RabbitMQ header وpayload. يستعيد worker السياق قبل المعالجة. لذلك يربط بحث واحد رحلة الطلب كلها.

ملف compose يستخدم profile اسمه `obs`، لذا لا تثقل أدوات المراقبة التشغيل العادي. الاحتفاظ في Prometheus يومان، ولا يحذف `obs-down` أي volume.
