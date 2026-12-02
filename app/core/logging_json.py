"""One JSON logging schema and a central, recursive secret redactor."""
from contextvars import ContextVar
from datetime import datetime, timezone
import json, logging, os, re, socket, sys

correlation_id: ContextVar[str] = ContextVar("correlation_id", default="")
_KEY = re.compile(r"password|passwd|secret|token|authorization|cookie|api[_-]?key|signature|credential", re.I)
_JWT = re.compile(r"\beyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\b")
_AUTH = re.compile(r"\b(?:Bearer|Basic)\s+[A-Za-z0-9._~+/=-]+", re.I)
_URLPASS = re.compile(r"(?P<prefix>[a-z][a-z0-9+.-]*://[^:/\s]+:)[^@/\s]+@", re.I)
_EMAIL = re.compile(r"\b([A-Za-z0-9._%+-])[^@\s]*(@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
_KNOWN = tuple(v for k,v in os.environ.items() if _KEY.search(k) and len(v)>=4)
STANDARD = ("ts","level","service","instance","event","message","correlation_id")

def redact(value, key=""):
    if _KEY.search(str(key)): return "[REDACTED]"
    if isinstance(value, dict): return {k:redact(v,k) for k,v in value.items()}
    if isinstance(value, (list,tuple)): return [redact(v) for v in value]
    if not isinstance(value, str): return value
    value=_JWT.sub("[REDACTED]", value); value=_AUTH.sub("[REDACTED]", value)
    value=_URLPASS.sub(lambda m:m.group("prefix")+"[REDACTED]@", value)
    for secret in _KNOWN: value=value.replace(secret,"[REDACTED]")
    return _EMAIL.sub(lambda m:m.group(1)+"***"+m.group(2), value)

class JsonFormatter(logging.Formatter):
    def __init__(self, service=None): super().__init__(); self.service=service or os.getenv("SERVICE_NAME","app")
    def format(self, record):
        event=getattr(record,"event",None) or record.name.rsplit(".",1)[-1]
        data={"ts":datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00","Z"),
              "level":record.levelname.lower(),"service":self.service,"instance":socket.gethostname(),
              "event":event,"message":record.getMessage(),"correlation_id":getattr(record,"correlation_id",None) or correlation_id.get()}
        for key in ("user_id","order_id","product_id","method","path","status","duration_ms","rpc","queue","attempt","error","recipient"):
            if hasattr(record,key): data[key]=getattr(record,key)
        if record.exc_info: data["error"]=self.formatException(record.exc_info).replace("\n"," | ")
        return json.dumps(redact(data),ensure_ascii=True,separators=(",",":"),default=str)

def configure_logging(service="app"):
    handler=logging.StreamHandler(sys.stdout); handler.setFormatter(JsonFormatter(service))
    root=logging.getLogger(); root.handlers[:]=[handler]; root.setLevel(os.getenv("LOG_LEVEL","INFO"))
    for name in ("uvicorn.access","uvicorn.error","sqlalchemy","pika"):
        logger=logging.getLogger(name); logger.handlers.clear(); logger.propagate=True

def log_extra(event, **values): return {"event":event, **values}
