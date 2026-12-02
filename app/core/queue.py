"""RabbitMQ topology, publishing and a small transactional-outbox dispatcher."""
import json
import logging
from datetime import datetime

import pika
from sqlalchemy import select, func
from sqlalchemy import text

from app.core.config import settings
from app.core.database import SessionLocal
from app.modules.orders.models import OutboxEvent
from app.core.logging_json import correlation_id, log_extra
from app.core.observability import OUTBOX, OUTBOX_PENDING, INSTANCE

log = logging.getLogger(__name__)
EXCHANGE = 'orders'; DLX = 'orders.dlx'; QUEUE = 'email.order_created'; DEAD = 'email.dead'

def _connection():
    return pika.BlockingConnection(pika.URLParameters(settings.rabbitmq_url))

def declare(channel):
    channel.exchange_declare(EXCHANGE, 'direct', durable=True)
    channel.exchange_declare(DLX, 'direct', durable=True)
    channel.queue_declare(DEAD, durable=True)
    channel.queue_bind(DEAD, DLX, 'dead')
    channel.queue_declare(QUEUE, durable=True)
    channel.queue_bind(QUEUE, EXCHANGE, 'email')
    # Each retry queue dead-letters to the main queue after its TTL. The worker routes
    # failures to the next one and the third failure to the dead-letter exchange.
    for attempt, ttl in ((1, 1000), (2, 5000), (3, 15000)):
        name = f'email.retry.{attempt}'
        channel.queue_declare(name, durable=True, arguments={
            'x-message-ttl': ttl, 'x-dead-letter-exchange': EXCHANGE,
            'x-dead-letter-routing-key': 'email',
        })

def publish(payload: dict, cid=''):
    connection = _connection()
    try:
        channel = connection.channel(); declare(channel); channel.confirm_delivery()
        payload={**payload,'correlation_id':cid or payload.get('correlation_id','')}
        channel.basic_publish(EXCHANGE, 'email', json.dumps(payload, default=str).encode('utf-8'),
            properties=pika.BasicProperties(delivery_mode=2, content_type='application/json',headers={'x-correlation-id':payload['correlation_id']}))
    finally:
        connection.close()

def enqueue_in_transaction(db, event_type: str, payload: dict):
    cid=correlation_id.get(); payload={**payload,'correlation_id':cid}
    db.add(OutboxEvent(event_type=event_type, payload=json.dumps(payload, default=str),correlation_id=cid))
    OUTBOX.labels('pending',INSTANCE).inc()

def dispatch_outbox(limit=100):
    """Best-effort publisher, serialized across API replicas with a DB lock.

    A message is published by one elected loop at a time.  This deliberately
    avoids a per-container publisher race; the durable outbox remains pending
    if RabbitMQ is unavailable.
    """
    db = SessionLocal()
    try:
        mysql_lock = db.bind.dialect.name == 'mysql'
        if mysql_lock and settings.outbox_single_publisher:
            acquired = db.execute(text("SELECT GET_LOCK('trendova_outbox_dispatch', 0)")).scalar()
            if acquired != 1:
                return 0
        rows = db.scalars(select(OutboxEvent).where(OutboxEvent.published_at.is_(None)).order_by(OutboxEvent.id).limit(limit)).all()
        OUTBOX_PENDING.labels(INSTANCE).set(db.scalar(select(func.count()).select_from(OutboxEvent).where(OutboxEvent.published_at.is_(None))) or 0)
        for row in rows:
            try:
                publish(json.loads(row.payload),row.correlation_id or '')
                row.published_at = datetime.utcnow()
                row.attempts += 1
                db.commit()
                OUTBOX.labels('published',INSTANCE).inc()
                log.info('Published outbox event',extra=log_extra('outbox_published',correlation_id=row.correlation_id or '',order_id=json.loads(row.payload).get('order',{}).get('id')))
            except Exception:
                row.attempts += 1; db.commit()
                log.warning('RabbitMQ unavailable; outbox event %s remains pending', row.id, exc_info=True)
                break
        return len(rows)
    finally:
        if db.bind.dialect.name == 'mysql' and settings.outbox_single_publisher:
            try: db.execute(text("SELECT RELEASE_LOCK('trendova_outbox_dispatch')"))
            except Exception: pass
        db.close()
