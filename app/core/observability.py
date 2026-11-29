"""Low-overhead Prometheus metrics shared by the API and worker."""
import socket
from prometheus_client import Counter, Gauge, Histogram

INSTANCE = socket.gethostname()
HTTP_REQUESTS = Counter("http_requests_total", "HTTP requests", ("method", "route", "status", "instance"))
HTTP_DURATION = Histogram("http_request_duration_seconds", "HTTP request duration", ("method", "route", "instance"), buckets=(.005,.01,.025,.05,.1,.25,.5,1,2.5,5,10))
HTTP_INFLIGHT = Gauge("http_requests_in_flight", "In-flight HTTP requests", ("instance",))
CACHE = Counter("cache_operations_total", "Cache outcomes", ("result", "instance"))
OUTBOX = Counter("outbox_events_total", "Outbox events", ("result", "instance"))
OUTBOX_PENDING = Gauge("outbox_pending", "Unpublished outbox rows", ("instance",))
GRPC_CALLS = Counter("inventory_grpc_calls_total", "Inventory RPC calls", ("rpc", "status", "instance"))
GRPC_DURATION = Histogram("inventory_grpc_call_duration_seconds", "Inventory RPC duration", ("rpc", "instance"), buckets=(.005,.01,.025,.05,.1,.25,.5,1,2.5,5,10))
DB_FALLBACK = Counter("database_replica_fallback_total", "Read replica fallbacks", ("reason", "instance"))
EMAILS = Counter("emails_total", "Email processing results", ("result", "instance"))
DLQ = Counter("messages_to_dlq_total", "Messages moved to the DLQ", ("instance",))
WORKER_PROCESSING = Histogram("worker_processing_seconds", "Worker message processing duration", ("result", "instance"), buckets=(.005,.01,.025,.05,.1,.25,.5,1,2.5,5,10,30))
WORKER_RETRIES = Gauge("worker_current_retry", "Current message retry attempt", ("instance",))
