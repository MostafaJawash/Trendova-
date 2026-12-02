# المقاييس ولوحة Grafana

| المقياس | labels | المعنى |
|---|---|---|
| `http_requests_total` | method, route, status, instance | عدد الطلبات؛ route هو القالب لا المسار الخام |
| `http_request_duration_seconds` | method, route, instance | histogram بزمن الاستجابة من 5ms إلى 10s |
| `http_requests_in_flight` | instance | الطلبات الجارية |
| `cache_operations_total` | result, instance | hit/miss/bypass |
| `outbox_events_total`, `outbox_pending` | result/instance | نشر outbox والمتبقي |
| `inventory_grpc_calls_total`, `inventory_grpc_call_duration_seconds` | rpc/status/instance | استدعاءات المخزون |
| `database_replica_fallback_total` | reason, instance | الرجوع إلى primary |
| `emails_total`, `messages_to_dlq_total`, `worker_processing_seconds` | result/instance | نتائج worker |

لوحة **Trendova - Is the system fine?** تسأل: هل الطابور يتراكم؟ هل 5xx يرتفع؟ ما p95/p50/p99؟ هل الحمل موزع على النسخ الثلاث؟ هل الخدمات up؟ هل البريد ينجح؟ وهل يوجد alert نشط؟ نستخدم p95 لأن المتوسط يخفي أبطأ 5% من الطلبات.
