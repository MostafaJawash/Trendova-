# السجلات والربط والحماية

الحقول الموحدة: `ts`, `level`, `service`, `instance`, `event`, `message`, `correlation_id`. والحقول السياقية عند توفرها: `user_id`, `order_id`, `product_id`, `method`, `path`, `status`, `duration_ms`, `rpc`, `queue`, `attempt`, `error`.

المسار: nginx يولد/يمرر المعرف؛ التطبيق يضعه في ContextVar؛ عميل gRPC يرسله باسم `x-correlation-id` ويقرأه Go interceptor؛ outbox يخزنه؛ RabbitMQ يحمله في header وpayload؛ worker يعيده إلى ContextVar. بحث Loki:

```logql
{service=~"nginx|app|inventory|worker"} | json | correlation_id="req6-demo-id"
```

الـformatter المركزي يحجب المفاتيح password/secret/token/authorization/cookie/api-key/signature، JWT وBearer/Basic وكلمات المرور داخل URL بصورة recursive. عناوين العملاء تصبح `a***@domain`. لا يسجل nginx query string أو headers/body. الإثبات الحي: `python scripts/grep_secrets.py --sentinel req6_known_secret` ويجب أن يكون `TOTAL_HITS=0`.
